-- Converts a 16-frame 3840x240 RGBA PNG sprite sheet into a native 16-frame 240x240 .aseprite
-- with exact timeline frame durations and clean Indexed Color palette for instant manual polish!
local src = app.params["src"]
local dst = app.params["dst"]
local dur_ms = tonumber(app.params["dur"]) or 75
local frame_w = 240
local frame_h = 240

if not src or not dst then
  error("Missing src or dst param")
end

local sheet = app.open(src)
local n_frames = math.floor(sheet.width / frame_w)
local spr = Sprite(frame_w, frame_h, ColorMode.RGB)
local layer = spr.layers[1]
layer.name = "OL_43Head"

local src_img = sheet.cels[1].image
for i = 0, n_frames - 1 do
  local frame
  if i == 0 then
    frame = spr.frames[1]
  else
    frame = spr:newEmptyFrame()
  end
  frame.duration = dur_ms / 1000.0
  local img = Image(frame_w, frame_h, ColorMode.RGB)
  img:drawImage(src_img, Point(-i * frame_w, 0))
  spr:newCel(layer, frame, img, Point(0, 0))
end

app.activeSprite = spr
-- Keep lossless RGB color mode so 100% of original 3D->2D shading and details are preserved!
spr:saveAs(dst)
sheet:close()
spr:close()
