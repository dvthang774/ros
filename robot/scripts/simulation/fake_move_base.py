#!/usr/bin/env python
import time

import actionlib
import rospy
from actionlib_msgs.msg import GoalStatus
from move_base_msgs.msg import MoveBaseAction, MoveBaseResult


class FakeMoveBaseServer(object):
    def __init__(self):
        self.action_name = rospy.get_param("~action_name", "move_base")
        self.success_delay_sec = float(rospy.get_param("~success_delay_sec", 1.5))

        self.server = actionlib.SimpleActionServer(
            self.action_name,
            MoveBaseAction,
            execute_cb=self._execute,
            auto_start=False,
        )
        self.server.start()
        rospy.loginfo(
            "fake_move_base ready: action_name=%s success_delay_sec=%.2f",
            self.action_name,
            self.success_delay_sec,
        )

    def _execute(self, goal):
        rospy.loginfo(
            "fake_move_base received goal: frame=%s x=%.3f y=%.3f",
            goal.target_pose.header.frame_id,
            goal.target_pose.pose.position.x,
            goal.target_pose.pose.position.y,
        )
        deadline = time.time() + max(self.success_delay_sec, 0.0)
        while not rospy.is_shutdown() and time.time() < deadline:
            if self.server.is_preempt_requested():
                self.server.set_preempted(text="fake_move_base preempted")
                return
            rospy.sleep(0.05)

        if self.server.is_preempt_requested():
            self.server.set_preempted(text="fake_move_base preempted")
            return

        self.server.set_succeeded(MoveBaseResult(), text="fake_move_base succeeded")


def main():
    rospy.init_node("fake_move_base")
    FakeMoveBaseServer()
    rospy.spin()


if __name__ == "__main__":
    main()
