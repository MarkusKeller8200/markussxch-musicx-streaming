settings.log.file.set(false)
settings.log.stdout.set(true)

# A local loop stands in for the later emergency rotation.
signal = single("/tmp/musicx.wav")
output.icecast(
  %mp3(bitrate=192, stereo=true, samplerate=44100),
  host="icecast", port=8000, password=environment.get("MUSICX_SOURCE"),
  mount="/musicx.mp3", name="MusiCX Test", public=false,
  signal
)
