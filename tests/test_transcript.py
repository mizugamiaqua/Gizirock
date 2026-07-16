import unittest
from pathlib import Path

from gizirock.transcript import (
    extract_speakers,
    format_segments,
    load_transcript,
    parse_vtt,
)

SAMPLE_VTT = Path(__file__).parent.parent / "examples" / "sample_meeting.vtt"

SIMPLE_VTT = """\
WEBVTT

00:00:01.000 --> 00:00:03.000
<v Alice>Hello everyone.</v>

00:00:03.500 --> 00:00:05.000
<v Alice>Let's get started.</v>

00:00:05.500 --> 00:00:08.000
<v Bob>Sounds good.</v>
"""

VTT_WITH_IDS_AND_NOTES = """\
WEBVTT

NOTE This is a comment

a1b2c3d4-0001
00:00:01.000 --> 00:00:03.000
<v Carol>First line
continues here.</v>
"""


class ParseVttTest(unittest.TestCase):
    def test_parses_speakers_and_text(self):
        segments = parse_vtt(SIMPLE_VTT)
        self.assertEqual(len(segments), 3)
        self.assertEqual(segments[0].speaker, "Alice")
        self.assertEqual(segments[0].text, "Hello everyone.")
        self.assertEqual(segments[2].speaker, "Bob")
        self.assertEqual(segments[0].start, "00:00:01.000")

    def test_ignores_notes_and_cue_ids_and_joins_multiline(self):
        segments = parse_vtt(VTT_WITH_IDS_AND_NOTES)
        self.assertEqual(len(segments), 1)
        self.assertEqual(segments[0].speaker, "Carol")
        self.assertEqual(segments[0].text, "First line continues here.")

    def test_no_voice_tag(self):
        segments = parse_vtt("WEBVTT\n\n00:00:01.000 --> 00:00:02.000\nplain text\n")
        self.assertEqual(len(segments), 1)
        self.assertEqual(segments[0].speaker, "")
        self.assertEqual(segments[0].text, "plain text")


class FormatSegmentsTest(unittest.TestCase):
    def test_merges_consecutive_same_speaker(self):
        formatted = format_segments(parse_vtt(SIMPLE_VTT))
        lines = formatted.splitlines()
        self.assertEqual(len(lines), 2)
        self.assertEqual(lines[0], "Alice: Hello everyone. Let's get started.")
        self.assertEqual(lines[1], "Bob: Sounds good.")


class ExtractSpeakersTest(unittest.TestCase):
    def test_unique_in_order(self):
        speakers = extract_speakers(parse_vtt(SIMPLE_VTT))
        self.assertEqual(speakers, ["Alice", "Bob"])


class LoadTranscriptTest(unittest.TestCase):
    def test_loads_sample_vtt(self):
        text = load_transcript(SAMPLE_VTT)
        self.assertIn("田中 太郎:", text)
        self.assertIn("佐藤 花子:", text)
        self.assertIn("7月24日", text)
        # 連続する同一話者の発言が1行にまとまっている
        self.assertEqual(
            sum(1 for line in text.splitlines() if line.startswith("佐藤 花子:")), 2
        )

    def test_missing_file(self):
        with self.assertRaises(FileNotFoundError):
            load_transcript("no_such_file.vtt")


if __name__ == "__main__":
    unittest.main()
