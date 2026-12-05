"""Checks for the B2W robot description, run by `colcon test`."""

import math
import pathlib
import shutil
import subprocess
import xml.etree.ElementTree as ET

import pytest
import xacro

PACKAGE_DIR = pathlib.Path(__file__).resolve().parents[1]
XACRO_FILE = PACKAGE_DIR / 'urdf' / 'b2w.urdf.xacro'
URDF_FILE = PACKAGE_DIR / 'urdf' / 'b2w.urdf'
PACKAGE_URI = 'package://b2w_description/'
LEGS = ('FL', 'FR', 'RL', 'RR')
SEGMENTS = ('hip', 'thigh', 'calf', 'foot')


@pytest.fixture(scope='module')
def urdf_string():
    return xacro.process_file(str(XACRO_FILE)).toxml()


@pytest.fixture(scope='module')
def robot(urdf_string):
    return ET.fromstring(urdf_string)


def _principal_moments(ixx, iyy, izz, ixy, ixz, iyz):
    """Return the eigenvalues of a symmetric inertia tensor, ascending."""
    off_diagonal = ixy * ixy + ixz * ixz + iyz * iyz
    if off_diagonal == 0.0:
        return sorted((ixx, iyy, izz))
    q = (ixx + iyy + izz) / 3.0
    p = math.sqrt(
        ((ixx - q) ** 2 + (iyy - q) ** 2 + (izz - q) ** 2 + 2.0 * off_diagonal) / 6.0)
    a, b, c = (ixx - q) / p, (iyy - q) / p, (izz - q) / p
    d, e, f = ixy / p, ixz / p, iyz / p
    det = a * (b * c - f * f) - d * (d * c - f * e) + e * (d * f - b * e)
    phi = math.acos(max(-1.0, min(1.0, det / 2.0))) / 3.0
    largest = q + 2.0 * p * math.cos(phi)
    smallest = q + 2.0 * p * math.cos(phi + 2.0 * math.pi / 3.0)
    return sorted((smallest, 3.0 * q - largest - smallest, largest))


def test_robot_name(robot):
    assert robot.get('name') == 'b2w'


def test_names_are_unique(robot):
    for tag in ('link', 'joint', 'material'):
        names = [element.get('name') for element in robot.findall(tag)]
        assert len(names) == len(set(names)), f'duplicate {tag} names'


def test_single_tree_rooted_at_base_link(robot):
    links = {link.get('name') for link in robot.findall('link')}
    parents = [joint.find('parent').get('link') for joint in robot.findall('joint')]
    children = [joint.find('child').get('link') for joint in robot.findall('joint')]
    assert set(parents) <= links
    assert set(children) <= links
    assert len(children) == len(set(children)), 'a link has two parent joints'
    assert links - set(children) == {'base_link'}


def test_every_link_has_an_inertial(robot):
    # Importers that turn every link into a rigid body (Isaac Sim, PyBullet)
    # make up a mass for links that have none.
    missing = [link.get('name') for link in robot.findall('link')
               if link.find('inertial') is None]
    assert not missing, f'links without <inertial>: {missing}'


def test_generated_urdf_is_up_to_date(urdf_string):
    committed = ET.canonicalize(URDF_FILE.read_text(), strip_text=True)
    assert committed == ET.canonicalize(urdf_string, strip_text=True), (
        'urdf/b2w.urdf is out of date; regenerate it with: '
        'cd urdf && xacro b2w.urdf.xacro -o b2w.urdf')


def test_actuated_joints(robot):
    joints = {j.get('name'): j for j in robot.findall('joint') if j.get('type') != 'fixed'}
    assert set(joints) == {f'{leg}_{seg}_joint' for leg in LEGS for seg in SEGMENTS}
    for name, joint in joints.items():
        limit = joint.find('limit')
        assert limit is not None, name
        assert float(limit.get('effort')) > 0, name
        assert float(limit.get('velocity')) > 0, name
        if name.endswith('_foot_joint'):
            assert joint.get('type') == 'continuous', name
        else:
            assert joint.get('type') == 'revolute', name
            assert float(limit.get('lower')) < float(limit.get('upper')), name


def test_fixed_joints_have_no_axis(robot):
    for joint in robot.findall("joint[@type='fixed']"):
        assert joint.find('axis') is None, joint.get('name')


def test_mesh_files_exist(robot):
    uris = [mesh.get('filename') for mesh in robot.iter('mesh')]
    assert uris
    for uri in uris:
        assert uri.startswith(PACKAGE_URI), uri
        assert (PACKAGE_DIR / uri[len(PACKAGE_URI):]).is_file(), uri


def test_visual_materials_are_defined(robot):
    defined = {material.get('name') for material in robot.findall('material')}
    for visual in robot.iter('visual'):
        materials = visual.findall('material')
        assert len(materials) == 1
        assert materials[0].get('name') in defined


def test_inertias_are_physical(robot):
    total_mass = 0.0
    for link in robot.findall('link'):
        inertial = link.find('inertial')
        if inertial is None:
            continue
        name = link.get('name')
        mass = float(inertial.find('mass').get('value'))
        i = {key: float(value) for key, value in inertial.find('inertia').attrib.items()}
        moments = _principal_moments(
            i['ixx'], i['iyy'], i['izz'], i['ixy'], i['ixz'], i['iyz'])
        assert mass > 0.0, name
        assert moments[0] > 0.0, f'{name}: inertia is not positive definite'
        assert moments[0] + moments[1] >= moments[2], f'{name}: violates triangle inequality'
        total_mass += mass
    # Unitree's 82.420 kg plus the 1 g token mass of each of the seven sensor frames.
    assert total_mass == pytest.approx(82.427, abs=0.0005)


@pytest.mark.skipif(shutil.which('check_urdf') is None,
                    reason='check_urdf (liburdfdom-tools) is not installed')
def test_check_urdf(urdf_string, tmp_path):
    urdf_file = tmp_path / 'b2w.urdf'
    urdf_file.write_text(urdf_string)
    result = subprocess.run(['check_urdf', str(urdf_file)], capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
