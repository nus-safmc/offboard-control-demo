from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
    return LaunchDescription([
        Node(
            package='px4_offboard',
            executable='offboard_control',
            name='offboard',
            output='screen',
            parameters=[
                {'radius': 0.2},
                {'altitude': 0.5},
                {'omega': 0.5}
            ]
        )
    ])
