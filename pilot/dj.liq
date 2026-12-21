settings.log.file.set(false)
settings.log.stdout.set(true)

tracks = playlist(mode="normal", "/music/rotation.m3u")
def transition(a, b)
  outgoing = fade.out(type="lin", duration=4., a.source)
  incoming = fade.in(type="lin", duration=4., b.source)
  add(normalize=false, [incoming, outgoing])
end

mix = cross(duration=4., transition, tracks)
output.icecast(
  %mp3(bitrate=192, stereo=true, samplerate=44100),
  host="icecast", port=8000, password=environment.get("MUSICX_SOURCE"),
  mount="/musicx.mp3", name="MusiCX Auto-DJ", public=false,
  fallible=true, mix
)
