settings.log.file.set(false)
settings.log.stdout.set(true)
# Keep two processing frames comfortably below the 40 ms timing budget.
settings.frame.duration.set(0.01)

def following()
  path = process.read("python3 /opt/musicx/next_track.py")
  request.create(path)
end
tracks = request.dynamic(following)
def transition(a, b)
  outgoing = fade.out(type="lin", duration=4., a.source)
  incoming = fade.in(type="lin", duration=4., b.source)
  add(normalize=false, [incoming, outgoing])
end

mix = cross(assume_autocue=false, duration=4., transition, tracks)
mix = normalize(target=-15., gain_max=3., gain_min=-10., mix)
destination = if environment.get("MUSICX_MOUNT") == "/smart.mp3" then "/smart.mp3" else "/musicx.mp3" end
output.icecast(
  %mp3(bitrate=192, stereo=true, samplerate=44100),
  host="icecast", port=8000, password=environment.get("MUSICX_SOURCE"),
  mount=destination, name=environment.get("MUSICX_STATION"), public=false,
  fallible=true, mix
)
