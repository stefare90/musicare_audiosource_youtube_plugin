import unittest
import urllib.request

from musicare_audio_plugin_sdk import AudioQuality, Track
from src.plugin import YouTubeAudioSourcePlugin


class TestYouTubePluginRealApi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plugin = YouTubeAudioSourcePlugin()

    def test_e2e_bennato_studio_upload_before_the_live(self):
        # Measured 2026-12-03: the live video had 30x the views and a better
        # YouTube position, and still won by 0.0026 before the canonical bonus
        # was raised; the plain upload must lead.
        track = Track(name="Un giorno credi", artists=["Edoardo Bennato"], duration_ms=218000)
        candidates = self.plugin.search_candidates(track)

        self.assertTrue(candidates, "Candidate search returned zero items")
        self.assertNotIn("(", candidates[0].title)
        for index, candidate in enumerate(candidates):
            if "(live" in candidate.title.lower():
                self.assertGreater(index, 0, "a live upload took the first slot")

    def test_e2e_emoji_title_finds_the_official_upload(self):
        # A symbol-only title has no words to compare: the artist and duration
        # gates plus the glyph bonus must still return the right upload.
        track = Track(name="🌈", artists=["Coldplay"], duration_ms=370000)
        candidates = self.plugin.search_candidates(track)

        self.assertTrue(candidates, "Candidate search returned zero items")
        self.assertIn("🌈", candidates[0].title)

    def test_e2e_search_and_cdn_handshake(self):
        track = Track(name="Come Together", artists=["The Beatles"], duration_ms=259000)
        candidates = self.plugin.search_candidates(track)

        self.assertGreater(len(candidates), 0, "Candidate search returned zero items")
        primary = candidates[0]
        self.assertTrue(bool(primary.id), "Primary candidate ID must not be empty")
        self.assertTrue(bool(primary.title), "Primary candidate title must not be empty")

        stream = self.plugin.resolve_stream(primary.id, AudioQuality.HIGH)
        self.assertTrue(stream.url.startswith("https://"), "Stream URL must use HTTPS")

        headers = {"User-Agent": stream.headers.get("User-Agent", "Mozilla/5.0"), "Range": "bytes=0-1024"}
        for k, v in stream.headers.items():
            headers[k] = v
        headers["Range"] = "bytes=0-1024"

        req = urllib.request.Request(stream.url, headers=headers)
        with urllib.request.urlopen(req, timeout=12) as response:
            status = response.getcode()
            self.assertIn(status, [200, 206], f"CDN returned unexpected HTTP status: {status}")
            data = response.read()
            self.assertGreater(len(data), 0, "CDN returned empty payload")


if __name__ == "__main__":
    unittest.main()
