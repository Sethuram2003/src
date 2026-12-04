# b2w_description

ROS 2 description package for the **Unitree B2W** wheel-legged robot. It provides the xacro/URDF model, meshes and an RViz viewer. It works in ROS 2 and with Isaac Sim's URDF importer.

## Contents

```
b2w_description/
├── urdf/
│   ├── b2w.urdf.xacro          entry point (edit this one)
│   ├── b2w_properties.xacro    masses, inertias, offsets, joint limits, collision sizes
│   ├── b2w_macros.xacro        leg, sensor-frame and inertial macros
│   ├── b2w_materials.xacro     fallback colours
│   └── b2w.urdf                plain URDF generated from the xacro, for Isaac Sim and other importers
├── meshes/                     COLLADA meshes (from Unitree)
├── launch/
│   ├── description.launch.py   robot_state_publisher only, for other packages to include
│   └── display.launch.py       description + joint sliders + RViz
├── config/
│   └── initial_positions.yaml  standing pose for the joint sliders
├── rviz/
│   └── display.rviz
└── test/
    └── test_urdf.py            model checks, run by colcon test
```

## Build

From the workspace root (the folder that contains `src/`):

```bash
rosdep install --from-paths src --ignore-src -y
colcon build --packages-select b2w_description
source install/setup.bash
```

## Use

```bash
ros2 launch b2w_description display.launch.py              # RViz with joint sliders
ros2 launch b2w_description display.launch.py gui:=false   # RViz, fixed standing pose
```

| Launch file | Argument | Default | Meaning |
|---|---|---|---|
| `display.launch.py` | `gui` | `true` | joint sliders (`joint_state_publisher_gui`) |
| | `rviz` | `true` | start RViz |
| | `rviz_config` | `rviz/display.rviz` | RViz config file |
| both | `model` | `urdf/b2w.urdf.xacro` | xacro or URDF to load |
| `description.launch.py` | `use_sim_time` | `false` | use the `/clock` topic |

Include the description from another package, such as a simulation or bringup package:

```python
IncludeLaunchDescription(
    PythonLaunchDescriptionSource(PathJoinSubstitution(
        [FindPackageShare('b2w_description'), 'launch', 'description.launch.py'])),
    launch_arguments={'use_sim_time': 'true'}.items())
```

### Regenerating `urdf/b2w.urdf`

`urdf/b2w.urdf` is generated; do not edit it by hand. After changing any `.xacro` file, regenerate it. xacro also installs with `pip install xacro`, so ROS is not required. `colcon test` fails if you forget.

```bash
cd urdf && xacro b2w.urdf.xacro -o b2w.urdf
```

## Isaac Sim

The URDF importer brings in the links, joints, meshes, collisions and masses. Like any URDF, this one does not define the sensors themselves, so you add the LiDAR, cameras and IMU in Isaac Sim on the frames provided.

1. **Import** `b2w_description/urdf/b2w.urdf`. Keep it inside the `b2w_description` folder, and keep that folder's name, so the importer can find the meshes (`package://b2w_description/meshes/...`).
2. **Importer options:**
   - **Fix Base Link:** off. It is a mobile robot.
   - **Merge Fixed Joints:** off, so `lidar_link`, `imu_link` and the camera frames stay as prims you can attach sensors to. Masses are right with either setting, because every link has an explicit inertia.
   - **Joint drives:** position drives for the 12 leg joints. Use velocity drives with stiffness 0 for the 4 wheel joints (`*_foot_joint`); otherwise the wheels act as brakes.
3. **Sensors:**
   - **LiDAR:** create an RTX LiDAR as a child of `lidar_link`, with no offset and no rotation. The frame is already x forward, z up.
   - **Cameras:** create them as children of `f_dc_link`, `r_dc_link`, `f_oc_link` and `r_oc_link`, **rotated 180° about X**. Isaac (USD) cameras look along −Z, while these ROS optical frames look along +Z.
   - **IMU:** create an IMU sensor under `imu_link`.
4. **ROS 2** (optional):
   - In Isaac Sim's ROS 2 bridge, publish `/clock`, `/joint_states` and the sensor topics. Set each sensor's `frame_id` to its link name, for example `lidar_link`.
   - For TF, run `ros2 launch b2w_description description.launch.py use_sim_time:=true`.

## Model

**Joints.** The 16 actuated joints and their limits are listed below. On every leg the axes point the same way, so a command means the same thing on both sides.

| Joint (`FL`, `FR`, `RL`, `RR`) | Type | Axis | Range (rad) | Effort (N·m) | Velocity (rad/s) |
|---|---|---|---|---|---|
| `<leg>_hip_joint` | revolute | x | −0.87 … 0.87 | 200 | 23 |
| `<leg>_thigh_joint` | revolute | y | −0.94 … 4.69 | 200 | 23 |
| `<leg>_calf_joint` | revolute | y | −2.82 … −0.43 | 320 | 14 |
| `<leg>_foot_joint` (wheel) | continuous | y | — | 20 | 50 |

**Frames.** All of these are fixed to `base_link`:

| Frame | What it is |
|---|---|
| `base_link` | root and body frame (x forward, z up); carries the body mass |
| `head_link`, `tail_link` | front and rear covers (mass and collision only) |
| `lidar_link` | 3D LiDAR on top of the head, 0.342 m forward and 0.179 m up |
| `imu_link` | IMU |
| `f_dc_link`, `r_dc_link` | front and rear depth camera: optical frame (z forward, x right, y down), pitched 45° down |
| `f_oc_link`, `r_oc_link` | front and rear camera: optical frame, looking straight ahead or back |

Total mass is 82.43 kg. The wheels have a radius of 0.113 m.

## Changes from Unitree's URDF

This package is based on `b2w_description.urdf` from Unitree's [unitree_ros](https://github.com/unitreerobotics/unitree_ros). The kinematics, masses, inertias and joint limits are unchanged: every frame is within 2 nm, and inertias differ only by rounding. The following was fixed:

- **Packaging.** The package now builds with `ament_cmake` and has launch files, an RViz config and tests.
- **Structure.** The model is split into xacro files with one mirrored leg macro. Where the four legs disagreed only in rounding, the most precise value is used.
- **Names.** `r_oc_ink` → `r_oc_link` and `head_Link` → `head_link`. The joint named `f_oc_link` is now `f_oc_joint`. Fixed joints are renamed from `joint_<x>` to `<x>_joint`, matching the leg joints. The robot is renamed from `b2w_description` to `b2w`.
- **Placeholders.** The sensor frames had CAD placeholder masses of 1e-15 kg, small enough to cause numerical trouble in physics engines. They now have a token 1 g inertia. The unused `logo_link` frame, which sat at an identity pose, was removed. The invalid `<axis xyz="0 0 0"/>` elements were removed from fixed joints.
- **Materials.** Each visual now has one material. The original had up to seven per visual, with export names such as `磨砂铝合金_033-effect`, and URDF parsers read only the first. The meshes keep their own embedded colours.
- **Collisions.**
  - The wheels are cylinders sized from the wheel meshes. They used to be the full visual mesh, which rolls badly.
  - The front-left thigh box now matches the other three legs.
  - Rotations are exact π fractions instead of 1.57, 1.5708 and 2.3562.

## Notes

- `robot_state_publisher` prints one warning at startup: *"The root link base_link has an inertia specified in the URDF, but KDL does not support a root link with an inertia."* It is harmless, because KDL is used only for kinematics here. The inertia stays on `base_link` so that simulators get the right mass.
- `meshes/base_link.dae` is 72 MB, so RViz and the Isaac Sim import take a while to load the body.
- The package has no Gazebo or `ros2_control` tags.

## Tests

```bash
colcon test --packages-select b2w_description
colcon test-result --verbose
```

The tests expand the xacro and check the result with `check_urdf`. They also check:

- the tree structure and joint limits
- that every mesh file exists and every link has a physically valid inertia
- that `urdf/b2w.urdf` matches the xacro

## License

BSD-3-Clause. The meshes and model data are © Unitree Robotics; see [LICENSE](LICENSE).
