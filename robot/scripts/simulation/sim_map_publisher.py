#!/usr/bin/env python
import rospy
from geometry_msgs.msg import Pose
from nav_msgs.msg import MapMetaData, OccupancyGrid


class SimMapPublisher(object):
    def __init__(self):
        self.map_topic = rospy.get_param("~map_topic", "/map")
        self.frame_id = rospy.get_param("~frame_id", "map")
        self.width = int(rospy.get_param("~width", 80))
        self.height = int(rospy.get_param("~height", 60))
        self.resolution = float(rospy.get_param("~resolution", 0.05))
        self.origin_x = float(rospy.get_param("~origin_x", -2.0))
        self.origin_y = float(rospy.get_param("~origin_y", -1.5))
        self.publish_rate_hz = float(rospy.get_param("~publish_rate_hz", 1.0))

        self.pub = rospy.Publisher(self.map_topic, OccupancyGrid, queue_size=1, latch=True)
        self._grid = self._build_grid()
        rospy.loginfo(
            "sim_map_publisher ready: map_topic=%s size=%sx%s resolution=%.3f",
            self.map_topic,
            self.width,
            self.height,
            self.resolution,
        )

    def _build_grid(self):
        data = [0] * (self.width * self.height)

        for x in range(self.width):
            data[x] = 100
            data[(self.height - 1) * self.width + x] = 100

        for y in range(self.height):
            data[y * self.width] = 100
            data[y * self.width + self.width - 1] = 100

        for x in range(20, 30):
            data[25 * self.width + x] = 100

        for y in range(10, 20):
            data[y * self.width + 45] = 100

        return data

    def spin(self):
        rate = rospy.Rate(self.publish_rate_hz)
        while not rospy.is_shutdown():
            self._publish_once()
            rate.sleep()

    def _publish_once(self):
        message = OccupancyGrid()
        message.header.stamp = rospy.Time.now()
        message.header.frame_id = self.frame_id
        message.info = MapMetaData()
        message.info.map_load_time = rospy.Time.now()
        message.info.resolution = self.resolution
        message.info.width = self.width
        message.info.height = self.height
        message.info.origin = Pose()
        message.info.origin.position.x = self.origin_x
        message.info.origin.position.y = self.origin_y
        message.info.origin.orientation.w = 1.0
        message.data = self._grid
        self.pub.publish(message)


def main():
    rospy.init_node("sim_map_publisher")
    SimMapPublisher().spin()


if __name__ == "__main__":
    main()
