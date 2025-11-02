# px4-offboard

This repository contains Python examples for offboard control on ROS2 with PX4.

Primary programs
- offboard position controller (launch): [launch/offboard_position_control.launch.py](/home/krithikh/ros2_ws/src/px4-offboard/launch/offboard_position_control.launch.py)  
- offboard controller node (main script): [px4_offboard/offboard_control.py](/home/krithikh/ros2_ws/src/px4-offboard/px4_offboard/offboard_control.py)  
(rostesting.py is used for testing)

Setup:

1. Create a workspace directory for ROS2
    E.g.:
    ```bash
    cd ~
    mkdir -p ~/ros2_ws/src
    cd ros2_ws/src
    ```
2. Clone this repository and the px4_msgs repository:
    ```bash
    git clone https://github.com/nus-safmc/offboard-control-demo.git
    cd ~/ros2_ws/src
    git clone https://github.com/PX4/px4_msgs.git
    ```
3.  Checkout the correct version of px4_msgs (Currently using 1.15):
    ```bash
    cd px4_msgs
    git fetch --all --tags
    git checkout release/1.15
    ```
4. Build and source the workspace
   - From your workspace root:
     ```bash
     cd ~/ros2_ws
     colcon build
     source install/setup.bash
     ```

## For the actual drone:
1. Establish a connection with the drone using esp_relay

2. Launch the offboard control node (Ensure desired parameters are set in the launch file)
    ```bash
    ros2 launch px4_offboard offboard_position_control.launch.py
    ```

## If using PX4 SITL:

1. Clone PX4_Autopilot repository (skip if previously done)
    ```bash
    cd ~
    git clone https://github.com/PX4/PX4-Autopilot.git
    ```
2. Launch PX4 SITL in new terminal
   ```bash
   cd ~/PX4-Autopilot
   make px4_sitl gz_x500
   ```
3. Start the Micro XRCE-DDS agent in new terminal
     ```bash
     MicroXRCEAgent udp4 -p 8888
     ```
4. Start QGroundControl (install this if you haven't already)

5. Launch the offboard demo (new terminal, workspace sourced)
     ```bash
     ros2 launch px4_offboard offboard_position_control.launch.py
     ```

Node behavior
- The controller publishes:
  - /fmu/in/offboard_control_mode (OffboardControlMode)
  - /fmu/in/trajectory_setpoint (TrajectorySetpoint)
  - /fmu/in/vehicle_command (VehicleCommand)
- It subscribes to:
  - /fmu/out/vehicle_status (change to /fmu/out/vehicle_status_v1 when using PX4 SITL) to monitor NAV/arming state
- The node sends repeated setpoints before requesting OFFBOARD and ARM (PX4 requires initial setpoints to be published).

Default parameters
- radius, altitude, omega — set in the launch file. To change:
  - Edit the launch file parameters or pass different parameters when launching.

Useful checks & troubleshooting
- Make sure workspace is sourced in every terminal that runs ROS2 commands:
  ```bash
  source ~/ros2_ws/install/setup.bash
  ```
- Confirm topics are present:
  ```bash
  ros2 topic list | grep fmu
  ros2 topic echo /fmu/out/vehicle_status_v1
  ros2 topic echo /fmu/in/offboard_control_mode
  ```
- Ensure MicroXRCEAgent is running and connected to PX4. If setpoints are not being accepted:
  - Verify setpoints are published at a steady rate (controller publishes continuously).
  - Wait for PX4 to receive ~10 setpoints before it will accept OFFBOARD mode.
  - If OFFBOARD does not engage automatically, enable Offboard in QGroundControl (Actions -> Mode -> Offboard).
- If the vehicle does not arm:
  - Check QGroundControl safety/arming settings.
  - Confirm VehicleCommand messages are appearing on /fmu/in/vehicle_command.
  - Check console/log output for nav/arming state printed by the node.

