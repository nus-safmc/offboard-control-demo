import rclpy
import numpy as np
from rclpy.node import Node
from rclpy.qos import QoSProfile, QoSReliabilityPolicy, QoSHistoryPolicy, QoSDurabilityPolicy

from px4_msgs.msg import OffboardControlMode
from px4_msgs.msg import TrajectorySetpoint
from px4_msgs.msg import VehicleCommand
from px4_msgs.msg import VehicleStatus

# To set up virtual serial port: sudo socat -d -d pty,link=/dev/ttyV0,raw,echo=0 TCP:10.73.87.27:9000
# To start microXRCEagent: sudo MicroXRCEAgent serial --dev /dev/ttyV0 -b 115200

class OffboardControl(Node):

    def __init__(self):
        super().__init__('minimal_publisher')
        
        # QoS profiles
        qos_profile_pub = QoSProfile(
            reliability=QoSReliabilityPolicy.BEST_EFFORT,
            durability=QoSDurabilityPolicy.TRANSIENT_LOCAL,
            history=QoSHistoryPolicy.KEEP_LAST,
            depth=0
        )

        qos_profile_sub = QoSProfile(
            reliability=QoSReliabilityPolicy.BEST_EFFORT,
            durability=QoSDurabilityPolicy.VOLATILE,
            history=QoSHistoryPolicy.KEEP_LAST,
            depth=0
        )

        self.status_sub = self.create_subscription(
            VehicleStatus,
            'fmu/out/vehicle_status',
            self.vehicle_status_callback,
            qos_profile_sub)
        self.publisher_offboard_mode = self.create_publisher(OffboardControlMode, 'fmu/in/offboard_control_mode', qos_profile_pub)
        self.publisher_trajectory = self.create_publisher(TrajectorySetpoint, 'fmu/in/trajectory_setpoint', qos_profile_pub)
        self.publisher_vehicle_command = self.create_publisher(VehicleCommand, 'fmu/in/vehicle_command', qos_profile_pub)
        timer_period = 0.3  # seconds
        self.timer = self.create_timer(timer_period, self.cmdloop_callback)
        self.dt = timer_period
        self.declare_parameter('radius', 0.1)
        self.declare_parameter('omega', 0.75)
        self.declare_parameter('altitude', 0.5)
        self.nav_state = VehicleStatus.NAVIGATION_STATE_MAX
        self.arming_state = VehicleStatus.ARMING_STATE_DISARMED
        self.theta = 0.0
        self.radius = self.get_parameter('radius').value
        self.omega = self.get_parameter('omega').value
        self.altitude = self.get_parameter('altitude').value
        self.height = 0.0
        self.offboard_setpoint_counter = 0
        self.elapsed_time = 0.0
 
    def vehicle_status_callback(self, msg):
        # TODO: handle NED->ENU transformation
        self.get_logger().info(f"NAV_STATUS: {msg.nav_state}")
        self.get_logger().info(f"  - offboard status: {VehicleStatus.NAVIGATION_STATE_OFFBOARD}")
        self.nav_state = msg.nav_state
        self.arming_state = msg.arming_state

    def cmdloop_callback(self):
        # Publish offboard control modes

        offboard_msg = OffboardControlMode()
        offboard_msg.timestamp = int(self.get_clock().now().nanoseconds / 1000)
        offboard_msg.position=True
        offboard_msg.velocity=False
        offboard_msg.acceleration=False

        self.elapsed_time += self.dt

        trajectory_msg = TrajectorySetpoint()

        #Land after 30s
        if(self.elapsed_time < 30.0):
            #Hover steadily for first 15s, then circle around start point
            if (self.elapsed_time < 15.0):
                trajectory_msg.position[0] = 0.0
                trajectory_msg.position[1] = 0.0
                trajectory_msg.position[2] = -self.altitude
                self.get_logger().info("Rising!")
            else:
                trajectory_msg.position[0] = self.radius * np.cos(self.theta)
                trajectory_msg.position[1] = self.radius * np.sin(self.theta)
                trajectory_msg.position[2] = -self.altitude
                self.get_logger().info("Circling!")
            self.publisher_offboard_mode.publish(offboard_msg)
            self.publisher_trajectory.publish(trajectory_msg)


            #PX4 requires at least 10 offboard commands & trajectory setpoints before offboard control mode can be set
            if self.offboard_setpoint_counter == 10:
                cmd_offboard = VehicleCommand()
                cmd_offboard.timestamp = int(self.get_clock().now().nanoseconds / 1000)
                cmd_offboard.command = VehicleCommand.VEHICLE_CMD_DO_SET_MODE
                cmd_offboard.param1 = 1.0
                cmd_offboard.param2 = 6.0
                cmd_offboard.target_system = 1
                cmd_offboard.target_component = 1
                cmd_offboard.source_system = 1
                cmd_offboard.source_component = 1
                cmd_offboard.confirmation = 0
                self.publisher_vehicle_command.publish(cmd_offboard)
                self.get_logger().info("Setting offboard!")
                
                cmd_arm = VehicleCommand()
                cmd_arm.timestamp = int(self.get_clock().now().nanoseconds / 1000)
                cmd_arm.command = VehicleCommand.VEHICLE_CMD_COMPONENT_ARM_DISARM
                cmd_arm.param1 = 1.0          # 1.0 = arm, 0.0 = disarm
                cmd_arm.target_system = 1
                cmd_arm.target_component = 1
                cmd_arm.source_system = 1
                cmd_arm.source_component = 1
                cmd_arm.confirmation = 0
                self.publisher_vehicle_command.publish(cmd_arm)
                self.get_logger().info("Arming now!")

            if self.offboard_setpoint_counter >10:
                if (self.nav_state != VehicleStatus.NAVIGATION_STATE_OFFBOARD):
                    cmd_offboard = VehicleCommand()
                    cmd_offboard.timestamp = int(self.get_clock().now().nanoseconds / 1000)
                    cmd_offboard.command = VehicleCommand.VEHICLE_CMD_DO_SET_MODE
                    cmd_offboard.param1 = 1.0
                    cmd_offboard.param2 = 6.0
                    cmd_offboard.target_system = 1
                    cmd_offboard.target_component = 1
                    cmd_offboard.source_system = 1
                    cmd_offboard.source_component = 1
                    cmd_offboard.confirmation = 0
                    self.publisher_vehicle_command.publish(cmd_offboard)
                    self.get_logger().info("Resetting offboard!")
                
                if (self.arming_state != VehicleStatus.ARMING_STATE_ARMED):
                    cmd_arm = VehicleCommand()
                    cmd_arm.timestamp = int(self.get_clock().now().nanoseconds / 1000)
                    cmd_arm.command = VehicleCommand.VEHICLE_CMD_COMPONENT_ARM_DISARM
                    cmd_arm.param1 = 1.0          # 1.0 = arm, 0.0 = disarm
                    cmd_arm.target_system = 1
                    cmd_arm.target_component = 1
                    cmd_arm.source_system = 1
                    cmd_arm.source_component = 1
                    cmd_arm.confirmation = 0
                    self.publisher_vehicle_command.publish(cmd_arm)
                    self.get_logger().info("Re-arming!")    
            
            
            
            if (self.nav_state == VehicleStatus.NAVIGATION_STATE_OFFBOARD and self.arming_state == VehicleStatus.ARMING_STATE_ARMED):
                self.theta = self.theta + self.omega * self.dt        
                self.get_logger().info("Moving!")
            
            if self.offboard_setpoint_counter < 12:
                self.offboard_setpoint_counter += 1
        else:
            cmd_land = VehicleCommand()
            cmd_land.timestamp = int(self.get_clock().now().nanoseconds / 1000)
            cmd_land.command = VehicleCommand.VEHICLE_CMD_NAV_LAND
            cmd_land.target_system = 1
            cmd_land.target_component = 1
            cmd_land.source_system = 1
            cmd_land.source_component = 1
            cmd_land.confirmation = 0
            self.publisher_vehicle_command.publish(cmd_land)
            self.get_logger().info("Landing!")

def main(args=None):
    rclpy.init(args=args)

    offboard_control = OffboardControl()

    rclpy.spin(offboard_control)

    offboard_control.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
