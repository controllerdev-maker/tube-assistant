import unittest

from moduli.pipeline_approval import upload_approval_pending


class UploadApprovalTests(unittest.TestCase):
    def test_no_pending_video_does_not_block(self):
        self.assertFalse(upload_approval_pending({}))

    def test_pending_video_blocks_until_approved(self):
        self.assertTrue(upload_approval_pending({"pending_video_approval": {"title": "Preview"}}))

    def test_approved_video_can_resume_pipeline(self):
        self.assertFalse(upload_approval_pending({
            "pending_video_approval": {"title": "Preview"},
            "video_upload_approved": True,
        }))


if __name__ == "__main__":
    unittest.main()
