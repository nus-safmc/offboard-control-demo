import rclpy
import numpy as np
from rclpy.node import Node
from rclpy.qos import QoSProfile, QoSReliabilityPolicy, QoSHistoryPolicy, QoSDurabilityPolicy

from px4_msgs.msg import OffboardControlMode
from px4_msgs.msg import TrajectorySetpoint
from px4_msgs.msg import VehicleCommand
from px4_msgs.msg import VehicleStatus
from px4_msgs.msg import VehicleLocalPosition
from px4_msgs.msg import VehicleOdometry

class Testing(Node):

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
            VehicleOdometry,
            'fmu/out/vehicle_odometry',
            self.vehicle_status_callback,
            qos_profile_sub)
        self.publisher_offboard_mode = self.create_publisher(OffboardControlMode, 'fmu/in/offboard_control_mode', qos_profile_pub)
        self.publisher_trajectory = self.create_publisher(TrajectorySetpoint, 'fmu/in/trajectory_setpoint', qos_profile_pub)
        self.publisher_vehicle_command = self.create_publisher(VehicleCommand, 'fmu/in/vehicle_command', qos_profile_pub)
        timer_period = 0.3  # seconds
        # self.timer = self.create_timer(timer_period, self.cmdloop_callback)
        self.dt = timer_period
        # self.nav_state = VehicleStatus.NAVIGATION_STATE_MAX
        # self.arming_state = VehicleStatus.ARMING_STATE_DISARMED
 
    def vehicle_status_callback(self, msg):
        # TODO: handle NED->ENU transformation
        self.getlogger().info("Received")
        self.get_logger().info(f"x: {msg.position}")
        self.get_logger().info(f"y: {VehicleOdometry.velocity}")
        # self.nav_state = msg.x
        # self.arming_state = msg.y



def main(args=None):
    rclpy.init(args=args)

    tester = Testing()

    rclpy.spin(tester)

    tester.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
