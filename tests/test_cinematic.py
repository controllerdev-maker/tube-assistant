import unittest
from moduli.cinematic import ScreenplayError, validate_screenplay

def sample():
    return {
        "title": "The Last Signal", "logline": "A robot discovers a signal.",
        "synopsis": "A robot follows a signal and finds its source.",
        "characters": [{"name": "Milo", "role": "robot", "visual_identity": "blue shell", "voice": "warm"}],
        "scenes": [{
            "heading": f"EXT. CITY - NIGHT {i}", "duration_seconds": 8,
            "visual_prompt": "A blue robot in a cinematic city, 16:9.",
            "action": "The robot follows a pulse.", "camera": "Wide shot, slow dolly.",
            "narration": "A signal appears.",
            "dialogue": [{"speaker": "Milo", "text": "I found it."}],
            "sound_design": "Electrical hum.", "transition": "cut",
        } for i in range(4)],
    }

class CinematicValidationTests(unittest.TestCase):
    def test_valid_screenplay_is_normalized(self):
        result = validate_screenplay(sample())
        self.assertEqual(result["schema_version"], 1)
        self.assertEqual(result["estimated_duration_seconds"], 32)
        self.assertEqual(result["status"], "draft")

    def test_rejects_too_few_scenes(self):
        data = sample()
        data["scenes"] = data["scenes"][:3]
        with self.assertRaises(ScreenplayError):
            validate_screenplay(data)

    def test_rejects_missing_visual_prompt(self):
        data = sample()
        data["scenes"][0]["visual_prompt"] = ""
        with self.assertRaises(ScreenplayError):
            validate_screenplay(data)

    def test_rejects_invalid_duration(self):
        data = sample()
        data["scenes"][0]["duration_seconds"] = 90
        with self.assertRaises(ScreenplayError):
            validate_screenplay(data)

if __name__ == "__main__":
    unittest.main()
