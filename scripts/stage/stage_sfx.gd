extends Node
class_name StageSfx

## 零外部資產的輕量復古動作戰鬥音效產生器（Godot 4.7.2）
## 啟動時一次性合成短促 16-bit PCM AudioStreamWAV 並跨場景快取，以小型 AudioStreamPlayer 池播放。

const MIX_RATE := 22050
const VOICE_COUNT := 8

static var _wav_cache: Dictionary = {}
var _voices: Array[AudioStreamPlayer] = []
var _next_voice: int = 0
var enabled: bool = true


func _ready() -> void:
	_ensure_cache()
	for i in range(VOICE_COUNT):
		var p := AudioStreamPlayer.new()
		p.volume_db = -8.0
		add_child(p)
		_voices.append(p)


func play(sfx_name: String, pitch_jitter: float = 0.06, vol_db: float = -8.0, base_pitch: float = 1.0) -> void:
	if not enabled or _voices.is_empty():
		return
	var stream: AudioStreamWAV = _wav_cache.get(sfx_name, null)
	if stream == null:
		return
	var p: AudioStreamPlayer = _voices[_next_voice]
	_next_voice = (_next_voice + 1) % _voices.size()
	p.stream = stream
	p.volume_db = vol_db
	var jitter: float = randf_range(-pitch_jitter, pitch_jitter) if pitch_jitter > 0.0 else 0.0
	p.pitch_scale = clampf(base_pitch + jitter, 0.5, 2.0)
	p.play()


static func _ensure_cache() -> void:
	if not _wav_cache.is_empty():
		return
	_wav_cache["slash"] = _make_sweep(0.11, 720.0, 210.0, 0.55, 0.35, 11)
	_wav_cache["slash_heavy"] = _make_sweep(0.18, 560.0, 110.0, 0.65, 0.45, 23)
	_wav_cache["hit"] = _make_impact(0.10, 240.0, 75.0, 0.55, 37)
	_wav_cache["hit_heavy"] = _make_impact(0.19, 190.0, 48.0, 0.72, 53)
	_wav_cache["hurt"] = _make_sweep(0.16, 360.0, 120.0, 0.50, 0.25, 71)
	_wav_cache["jump"] = _make_sweep(0.12, 240.0, 560.0, 0.35, 0.05, 89)
	_wav_cache["dash"] = _make_sweep(0.09, 480.0, 260.0, 0.30, 0.40, 101)
	_wav_cache["switch"] = _make_chime(0.18, [523.25, 783.99], 0.42)
	_wav_cache["fever"] = _make_chime(0.38, [440.0, 554.37, 659.25, 880.0], 0.50)
	_wav_cache["ko"] = _make_impact(0.28, 300.0, 42.0, 0.75, 131)
	_wav_cache["warn"] = _make_chime(0.10, [880.0, 1174.66], 0.28)
	_wav_cache["rank_up"] = _make_chime(0.22, [587.33, 880.0, 1174.66], 0.42)
	_wav_cache["counter"] = _make_chime(0.16, [1046.50, 1318.51], 0.45)
	_wav_cache["combo_break"] = _make_sweep(0.20, 320.0, 95.0, 0.42, 0.20, 149)


static func _samples_to_wav(samples: PackedFloat32Array) -> AudioStreamWAV:
	var n: int = samples.size()
	var bytes := PackedByteArray()
	bytes.resize(n * 2)
	for i in range(n):
		var v: int = clampi(int(round(samples[i] * 32767.0)), -32768, 32767)
		bytes[i * 2] = v & 0xFF
		bytes[i * 2 + 1] = (v >> 8) & 0xFF
	var wav := AudioStreamWAV.new()
	wav.format = AudioStreamWAV.FORMAT_16_BITS
	wav.mix_rate = MIX_RATE
	wav.stereo = false
	wav.data = bytes
	return wav


static func _make_sweep(dur: float, f0: float, f1: float, amp: float, noise_mix: float, seed_val: int) -> AudioStreamWAV:
	var n: int = maxi(1, int(dur * MIX_RATE))
	var out := PackedFloat32Array()
	out.resize(n)
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_val
	var phase: float = 0.0
	for i in range(n):
		var u: float = float(i) / float(n)
		var env: float = pow(1.0 - u, 1.6) * minf(1.0, u * 18.0)
		var freq: float = lerpf(f0, f1, u)
		phase += TAU * freq / float(MIX_RATE)
		var tone: float = 0.7 * sin(phase) + 0.3 * signf(sin(phase))
		var nz: float = rng.randf_range(-1.0, 1.0)
		out[i] = (tone * (1.0 - noise_mix) + nz * noise_mix) * env * amp
	return _samples_to_wav(out)


static func _make_impact(dur: float, f0: float, f1: float, amp: float, seed_val: int) -> AudioStreamWAV:
	var n: int = maxi(1, int(dur * MIX_RATE))
	var out := PackedFloat32Array()
	out.resize(n)
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_val
	var phase: float = 0.0
	for i in range(n):
		var u: float = float(i) / float(n)
		var env: float = pow(1.0 - u, 2.2)
		var freq: float = lerpf(f0, f1, minf(1.0, u * 2.2))
		phase += TAU * freq / float(MIX_RATE)
		var punch: float = sin(phase)
		var crack: float = rng.randf_range(-1.0, 1.0) * pow(1.0 - u, 3.4)
		out[i] = clampf((punch * 0.65 + crack * 0.70) * env * amp, -1.0, 1.0)
	return _samples_to_wav(out)


static func _make_chime(dur: float, freqs: Array, amp: float) -> AudioStreamWAV:
	var n: int = maxi(1, int(dur * MIX_RATE))
	var out := PackedFloat32Array()
	out.resize(n)
	var note_cnt: int = maxi(1, freqs.size())
	var seg_len: float = 1.0 / float(note_cnt)
	var phase: float = 0.0
	for i in range(n):
		var u: float = float(i) / float(n)
		var idx: int = mini(note_cnt - 1, int(u / seg_len))
		var local_u: float = clampf((u - float(idx) * seg_len) / seg_len, 0.0, 1.0)
		var env: float = pow(1.0 - u, 1.1) * minf(1.0, local_u * 14.0)
		var freq: float = float(freqs[idx])
		phase += TAU * freq / float(MIX_RATE)
		out[i] = (0.75 * sin(phase) + 0.25 * sin(phase * 2.0)) * env * amp
	return _samples_to_wav(out)
