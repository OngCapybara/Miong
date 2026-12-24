import subprocess

class EyesCam:
    def __init__(self, cam_idx=2):
        self.cam_idx = str(cam_idx)

    def jepret_base64(self) -> str:
        res = subprocess.run(
            ["./cpp_core/eyes_cam", self.cam_idx],
            capture_output=True, text=True
        )
        return res.stdout.strip()
