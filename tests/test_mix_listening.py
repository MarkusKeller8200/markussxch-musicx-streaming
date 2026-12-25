import csv
from pathlib import Path
import tempfile
import unittest
import wave

from mix_listening import export, levels


class MixListening(unittest.TestCase):
    def test_silence_and_limits(self):
        self.assertEqual(levels(bytes(8)),(None,0,0))
        self.assertEqual(levels(b"\xff\x7f\x00\x80")[1:],(32768,2))

    def test_pair_keeps_raw_levels_and_existing_results(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder)/"trial"
            raw = [bytes(16),b"\x01\x00"*8]
            export(target,[[(x,levels(x)) for x in raw]])
            with self.assertRaises(FileExistsError):
                export(target,[])
            clips = []
            for letter in "AB":
                with wave.open(str(target/("01-"+letter+".wav")),"rb") as wav:
                    self.assertEqual((wav.getnchannels(),wav.getframerate()),(2,44100))
                    clips.append(wav.readframes(4))
            self.assertCountEqual(clips,raw)
            with (target/"Bewertung.csv").open(encoding="utf-8-sig") as f:
                self.assertEqual(list(csv.reader(f,delimiter=";"))[1],["1","","","",""])
