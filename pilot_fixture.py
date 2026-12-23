"""Create a small, synthetic set outside an existing station."""
from pathlib import Path
import argparse
import subprocess
from radio_files import decoder


def generate(root):
    exe=decoder()
    if not exe:
        raise RuntimeError("FFmpeg required")
    root.mkdir(exist_ok=False)
    (root/"music").mkdir()
    (root/"emergency").mkdir()
    tones=[("emergency/backup",330,8),("music/a",440,40),
           ("music/b",660,42),("music/c",550,44)]
    for name,hz,seconds in tones:
        subprocess.run([exe,"-nostdin","-v","error","-n","-f","lavfi","-i",
                        f"sine=frequency={hz}:sample_rate=44100:duration={seconds}",
                        "-af","tremolo=f=2:d=0.6,volume=0.35","-ac","2",
                        "-metadata",f"title=Test {hz} Hz","-metadata","artist=Pilot",
                        "-metadata","TBPM=120","-b:a","320k",str(root/(name+".mp3"))],
                       check=True,timeout=60)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("new_folder",type=Path)
    generate(parser.parse_args().new_folder)
