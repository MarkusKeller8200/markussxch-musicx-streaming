settings.log.file.set(false)
settings.log.stdout.set(true)

# Locally approved backup, independent of Core.
signal = single("/emergency/backup.mp3")
output.icecast(
  %mp3(bitrate=192, stereo=true, samplerate=44100),
  host="icecast", port=8000, password=environment.get("MUSICX_SOURCE"),
  mount="/smart.mp3", name="MusiCXtream Reserve", public=false,
  signal
)
