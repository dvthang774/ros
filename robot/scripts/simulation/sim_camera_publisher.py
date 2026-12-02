#!/usr/bin/env python
import base64
import time

import rospy
from sensor_msgs.msg import CompressedImage


JPEG_BASE64 = (
    "/9j/4AAQSkZJRgABAQAAAQABAAD/2wCEAAkGBxAQEBAQEBAPDw8PDw8PDw8PDw8PDw8QFREWFhUR"
    "FRUYHSggGBolGxUVITEhJSkrLi4uFx8zODMsNygtLisBCgoKDg0OGhAQGy0lHyUtLS0tLS0tLS0t"
    "LS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLf/AABEIAAEAAQMBIgACEQEDEQH/"
    "xAAXAAEBAQEAAAAAAAAAAAAAAAAAAQID/8QAFBABAAAAAAAAAAAAAAAAAAAAAP/aAAwDAQACEAMQ"
    "AAAB6gD/xAAZEAEBAQEBAQAAAAAAAAAAAAABEQIhMWH/2gAIAQEAAT8ArM1aM4n/xAAUEQEAAAAA"
    "AAAAAAAAAAAAAA/9oACAECAQE/AFP/xAAUEQEAAAAAAAAAAAAAAAAAAAAA/9oACAEDAQE/AFP/2Q=="
)


class SimCameraPublisher(object):
    def __init__(self):
        self.camera_topic = rospy.get_param("~camera_topic", "/camera/rgb/image_raw/compressed")
        self.frame_id = rospy.get_param("~frame_id", "camera_link")
        self.publish_rate_hz = float(rospy.get_param("~publish_rate_hz", 2.0))
        self.payload = base64.b64decode(JPEG_BASE64)

        self.pub = rospy.Publisher(self.camera_topic, CompressedImage, queue_size=2)
        rospy.loginfo(
            "sim_camera_publisher ready: camera_topic=%s publish_rate_hz=%.2f",
            self.camera_topic,
            self.publish_rate_hz,
        )

    def spin(self):
        rate = rospy.Rate(self.publish_rate_hz)
        while not rospy.is_shutdown():
            message = CompressedImage()
            message.header.stamp = rospy.Time.now()
            message.header.frame_id = self.frame_id
            message.format = "jpeg"
            message.data = self.payload
            self.pub.publish(message)
            rate.sleep()


def main():
    rospy.init_node("sim_camera_publisher")
    SimCameraPublisher().spin()


if __name__ == "__main__":
    main()
