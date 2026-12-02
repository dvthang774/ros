#!/usr/bin/env python
from __future__ import print_function

import os
import signal
import subprocess
import sys
import time

import rospy
from sensor_msgs.msg import CompressedImage


class RosCompressedToRtsp(object):
    def __init__(self):
        self.topic = os.environ.get("CAMERA_GATEWAY_ROS_COMPRESSED_TOPIC", "/camera_01/rgb/image_raw/compressed")
        self.ffmpeg_bin = os.environ.get("FFMPEG_BIN", "ffmpeg")
        self.output_fps = float(os.environ.get("CAMERA_GATEWAY_OUTPUT_FPS", "12") or "12")
        self.output_size = os.environ.get("CAMERA_GATEWAY_OUTPUT_SIZE", "480x360")
        self.x264_preset = os.environ.get("CAMERA_GATEWAY_X264_PRESET", "ultrafast")
        self.x264_tune = os.environ.get("CAMERA_GATEWAY_X264_TUNE", "zerolatency")
        self.x264_gop = os.environ.get("CAMERA_GATEWAY_X264_GOP", "12")
        self.x264_crf = os.environ.get("CAMERA_GATEWAY_X264_CRF", "28")
        self.x264_maxrate = os.environ.get("CAMERA_GATEWAY_X264_MAXRATE", "1500k")
        self.x264_bufsize = os.environ.get("CAMERA_GATEWAY_X264_BUFSIZE", "1500k")
        self.rtsp_host = os.environ.get("MEDIAMTX_RTSP_PUBLISH_HOST", "127.0.0.1")
        self.rtsp_port = os.environ.get("MEDIAMTX_RTSP_PUBLISH_PORT", "8554")
        self.stream_path = os.environ.get("MEDIAMTX_STREAM_PATH", "camera_1")
        self.min_frame_interval = 1.0 / max(self.output_fps, 1.0)
        self.last_frame_sent_at = 0.0
        self.ffmpeg = None

    def build_ffmpeg_command(self):
        filters = []
        if self.output_fps > 0:
            filters.append("fps=%s" % self.output_fps)
        if self.output_size:
            width, height = self.output_size.split("x", 1)
            filters.append("scale=%s:%s:flags=fast_bilinear" % (width, height))

        command = [
            self.ffmpeg_bin,
            "-hide_banner",
            "-loglevel", "warning",
            "-fflags", "nobuffer",
            "-flags", "low_delay",
            "-f", "mjpeg",
            "-use_wallclock_as_timestamps", "1",
            "-i", "-",
        ]
        if filters:
            command.extend(["-vf", ",".join(filters)])
        command.extend([
            "-an",
            "-c:v", "libx264",
            "-preset", self.x264_preset,
            "-tune", self.x264_tune,
            "-pix_fmt", "yuv420p",
            "-g", self.x264_gop,
            "-crf", self.x264_crf,
            "-maxrate", self.x264_maxrate,
            "-bufsize", self.x264_bufsize,
            "-sc_threshold", "0",
            "-rtsp_transport", "tcp",
            "-f", "rtsp",
            "rtsp://%s:%s/%s" % (self.rtsp_host, self.rtsp_port, self.stream_path),
        ])
        return command

    def start_ffmpeg(self):
        command = self.build_ffmpeg_command()
        rospy.loginfo("camera gateway publisher mode: ros_compressed_topic")
        rospy.loginfo("camera gateway source topic: %s", self.topic)
        rospy.loginfo("camera gateway output fps: %s", self.output_fps)
        rospy.loginfo("camera gateway output size: %s", self.output_size)
        rospy.loginfo("camera gateway rtsp target: rtsp://%s:%s/%s", self.rtsp_host, self.rtsp_port, self.stream_path)
        self.ffmpeg = subprocess.Popen(command, stdin=subprocess.PIPE)

    def on_image(self, message):
        if self.ffmpeg is None or self.ffmpeg.poll() is not None:
            rospy.signal_shutdown("ffmpeg exited")
            return

        now = time.time()
        if (now - self.last_frame_sent_at) < self.min_frame_interval:
            return

        image_format = (message.format or "").lower()
        if "jpeg" not in image_format and "jpg" not in image_format:
            return

        try:
            self.ffmpeg.stdin.write(message.data)
            self.ffmpeg.stdin.flush()
            self.last_frame_sent_at = now
        except IOError:
            rospy.signal_shutdown("failed writing to ffmpeg stdin")

    def shutdown(self):
        if self.ffmpeg is None:
            return
        try:
            if self.ffmpeg.stdin:
                self.ffmpeg.stdin.close()
        except Exception:
            pass
        try:
            self.ffmpeg.terminate()
        except Exception:
            pass
        try:
            self.ffmpeg.wait()
        except Exception:
            pass


def main():
    rospy.init_node("ros_compressed_to_rtsp", anonymous=False)
    bridge = RosCompressedToRtsp()
    bridge.start_ffmpeg()
    rospy.on_shutdown(bridge.shutdown)
    rospy.Subscriber(bridge.topic, CompressedImage, bridge.on_image, queue_size=1)
    rospy.spin()


if __name__ == "__main__":
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    main()
