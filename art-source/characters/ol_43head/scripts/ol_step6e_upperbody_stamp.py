"""
STAY 上半身原畫貼回 (Upper-body Stamp) — 方法 1 原型
把 master_right_840.png 的頭、脖子、身體直接縮到 240 畫布（每格取中位數最接近的原色，不混色），
再用 3D 彩色渲染算出的光流（每個像素的位移，含胸部彈跳等局部變形）逐幀扭曲貼回；
扭曲時只「搬動」原畫像素、不混色，所以線條保持銳利，只覆蓋該部件可見的像素（手臂、剪刀在前方的地方不會被蓋掉）。
用法：python ol_step6e_upperbody_stamp.py <ol_43head 資料夾> <輸入240序列圖> <partid資料夾> <輸出.png> [color資料夾，預設=partid旁的 color]
之後可再接 ol_step6d_structure_pass.py。
對齊參數（scale, oy, ox）是以第 1 幀自動搜尋得到；換原畫或換鏡頭時要重新找。
"""
import sys, numpy as np, cv2
from PIL import Image
import importlib.util, os
_sp=importlib.util.spec_from_file_location('sp', os.path.join(os.path.dirname(os.path.abspath(__file__)),'ol_step6d_structure_pass.py'))
sp=importlib.util.module_from_spec(_sp); _sp.loader.exec_module(sp)
B=sys.argv[1]; SHEET, PIDDIR, OUT = sys.argv[2], sys.argv[3], sys.argv[4]
import os as _os
COLDIR = sys.argv[5] if len(sys.argv) > 5 else _os.path.join(_os.path.dirname(_os.path.normpath(PIDDIR)), 'color')
BOUNCE_GAIN = float(_os.environ.get('BOUNCE_GAIN', '2.0'))   # 胸部彈性放大倍率：1=照 3D 原樣，2=加倍
FLOW_SMOOTH = 10.0
HEM_Y = 148      # 裙擺大約位置（240 畫布 y），以下的暖色像素不從原畫取
WAIST_ROW = 418  # 原畫 master_*_840 的腰線（馬甲與裙子交界）列
# 走路等大幅度動作：光流在裙子／腿交界不準，會把原畫裙子扯成細絲 → 只貼腰線以上，裙子保留 3D 版本
# 預設：檔名含 move 時自動開啟；可用環境變數 KEEP_3D_SKIRT=0/1 強制指定
_ks=_os.environ.get('KEEP_3D_SKIRT')
KEEP_3D_SKIRT=(_ks=='1') if _ks is not None else ('move' in _os.path.basename(SHEET).lower())


def gray4(i):
    a = np.array(Image.open(f'{COLDIR}/f{i:02d}.png').convert('RGBA')).astype(np.float32)
    return cv2.cvtColor((a[..., :3] * (a[..., 3:] / 255)).astype(np.uint8), cv2.COLOR_RGB2GRAY)


def flow_240(i, g1):
    """第 i 幀每個 240 像素 → 第 1 幀對應位置的位移 (dy, dx)"""
    if i == 1:
        return np.zeros((240, 240, 2), np.float32)
    f = cv2.calcOpticalFlowFarneback(gray4(i), g1, None, 0.5, 5, 25, 5, 7, 1.5, 0)
    f = cv2.GaussianBlur(f, (0, 0), FLOW_SMOOTH)
    f = f.reshape(240, 4, 240, 4, 2).mean((1, 3)) / 4.0
    return np.stack([f[..., 1], f[..., 0]], -1)
SIDE='left' if 'left' in _os.path.basename(SHEET).lower() else 'right'
M=np.array(Image.open(f'{B}/master_{SIDE}_840.png').convert('RGB')).astype(np.float32)
bg=M[5,5]
def make_patch(k, oy, ox, method):
    """以 240 畫布座標輸出 patch（含 alpha）"""
    out=np.zeros((240,240,4),np.uint8)
    f=1/k
    for y in range(240):
        for x in range(240):
            my0,mx0=(y-oy)*f,(x-ox)*f
            if my0<0 or mx0<0 or my0+f>=840 or mx0+f>=840: continue
            blk=M[int(my0):int(my0+f), int(mx0):int(mx0+f)].reshape(-1,3)
            if method=='nearest':
                c=M[int(my0+f/2),int(mx0+f/2)]
            else:
                med=np.median(blk,0); c=blk[np.argmin(((blk-med)**2).sum(1))]
            if np.abs(c-bg).sum()<30: continue
            out[y,x,:3]=c; out[y,x,3]=255
    return out
sheet=np.array(Image.open(SHEET))
pids=[sp.pid_240(f'{PIDDIR}/f{i+1:02d}.png') for i in range(16)]
H,T=sp.NAMES.index('Head'),sp.NAMES.index('Torso')

def auto_align(ids, fr0, p0):
    """以第 1 幀搜尋原畫縮放 k 與位移 (oy, ox)，讓原畫和 3D 畫面在該部件範圍最吻合"""
    mask=np.isin(p0,ids); ys,xs=np.where(mask)
    mfg=np.abs(M-bg).sum(-1)>30; mys,mxs=np.where(mfg)
    _Mi=Image.fromarray(M.astype(np.uint8))
    hy,hx=np.where(np.isin(p0,[H]))
    best=None
    for k in np.arange(0.150,0.1755,0.001):
        n=int(round(840*k)); sm=np.array(_Mi.resize((n,n),Image.BOX)).astype(np.float32)
        oy0=int(round(hy.min()-mys.min()*k)); ox0=int(round(hx.mean()-mxs.mean()*k))
        for oy in range(oy0-8,oy0+9):
            for ox in range(ox0-10,ox0+11):
                sy,sx=ys-oy,xs-ox
                ok=(sy>=0)&(sy<n)&(sx>=0)&(sx<n)
                if ok.mean()<0.95: continue
                d=np.abs(sm[sy[ok],sx[ok]]-fr0[ys[ok],xs[ok],:3]).mean()
                if best is None or d<best[0]: best=(d,k,oy,ox)
    return best
_fr0=sheet[:,0:240].astype(np.float32)
# Lock Head & Torso to the EXACT same scale k and vertical offset oy -> 0.0px double-chin jump at neck seam!
_bh=auto_align([H],_fr0,pids[0])
_kh,_oyh,_oxh=_bh[1],_bh[2],_bh[3]
# Allow torso at most +-1px horizontal shift (for walk forward lean), NEVER changing k or oy!
_mask_t=np.isin(pids[0],[T]); _yst,_xst=np.where(_mask_t)
_nt=int(round(840*_kh)); _smt=np.array(Image.fromarray(M.astype(np.uint8)).resize((_nt,_nt),Image.BOX)).astype(np.float32)
_best_t=None
for _ox_try in range(_oxh-1,_oxh+2):
    _sy,_sx=_yst-_oyh,_xst-_ox_try
    _ok=(_sy>=0)&(_sy<_nt)&(_sx>=0)&(_sx<_nt)
    if _ok.mean()<0.95: continue
    _dt=np.abs(_smt[_sy[_ok],_sx[_ok]]-_fr0[_yst[_ok],_xst[_ok],:3]).mean()
    if _best_t is None or _dt<_best_t[0]: _best_t=(_dt,_ox_try)
_oxt=_best_t[1] if _best_t is not None else _oxh
_err_t=_best_t[0] if _best_t is not None else _bh[0]
print(f'[{SIDE}] head: k={_kh:.3f} oy={_oyh} ox={_oxh} 誤差={_bh[0]:.1f} | torso(locked k,oy): ox={_oxt} 誤差={_err_t:.1f}')
regions={'head':(_kh,_oyh,_oxh,[H]), 'torso':(_kh,_oyh,_oxt,[T])}
method='median'
patches={r:make_patch(k,oy,ox,method) for r,(k,oy,ox,_) in regions.items()}
# 身體 patch 只保留裙擺以上：裙擺下方偏暖色（絲襪、膚色）與大腿間較亮的紫色外套內襯一律不貼，交給 3D 原本的腿
_t=patches['torso']; _yy=np.arange(240)[:,None]
_r,_g,_b=[_t[...,c].astype(int) for c in range(3)]
_tlum=(_r*299+_g*587+_b*114)//1000
_skirt_bot_y=int(round(_oyh + 498.0 * _kh))
_drop_warm=(_yy>=HEM_Y)&(_r>_b)
_drop_lining=(_yy>=_skirt_bot_y)&((_tlum>64)|(_b>100))
_t[(_drop_warm|_drop_lining)&(_t[...,3]>0),3]=0
if KEEP_3D_SKIRT:
    _waist_y=int(round(_oyh + WAIST_ROW * _kh))
    _t[(_yy>=_waist_y)&(_t[...,3]>0),3]=0
    print(f'[KEEP_3D_SKIRT] 身體 patch 只保留 y<{_waist_y}（腰線以上），裙子用 3D')
# 設計上的破洞：原始序列中 >=50% 影格都是膚色的位置（外擴 1px 容許呼吸位移）
_sk=[]
for _i in range(16):
    _f=sheet[:,_i*240:(_i+1)*240,:3].astype(int)
    _sk.append((_f[...,0]>140)&(_f[...,0]-_f[...,2]>30))
from scipy import ndimage as _nd
DESIGN_HOLE=_nd.binary_dilation(np.mean(_sk,0)>=0.5, iterations=1)
res=[]
g1=gray4(1)
for i in range(16):
    fr=sheet[:,i*240:(i+1)*240].copy(); p=pids[i]
    fl=flow_240(i+1, g1)
    yy,xx=np.mgrid[0:240,0:240]
    sy=np.clip(np.rint(yy+fl[...,0]).astype(int),0,239)
    sx=np.clip(np.rint(xx+fl[...,1]).astype(int),0,239)
    for r,(k,oy,ox,ids) in regions.items():
        mask=np.isin(p,ids)
        if r=='torso' and BOUNCE_GAIN!=1.0 and mask.any():
            # 只放大「相對於身體整體」的局部變形（胸部彈跳），脖子/頸環區 (t_top..t_top+4) 平滑收斂回 1.0 避免拉斷下巴接縫
            base=np.median(fl[mask],0)
            t_top=int(np.where(mask)[0].min())
            ramp=np.clip((yy - (t_top + 4.0)) / 5.0, 0.0, 1.0)[..., None]
            gain_map=1.0 + (BOUNCE_GAIN - 1.0) * ramp
            f2=base+gain_map*(fl-base)
            sy2=np.clip(np.rint(yy+f2[...,0]).astype(int),0,239)
            sx2=np.clip(np.rint(xx+f2[...,1]).astype(int),0,239)
            warped=patches[r][sy2,sx2]
            warped_t=warped
        else:
            warped=patches[r][sy,sx]
            if r=='torso': warped_t=warped
        ok=mask&(warped[...,3]>0)
        fr[ok,:3]=warped[ok,:3]
    # 清掉裙擺下方 3D Torso 殘留的假接縫／橫條／雜點（凡在裙擺 patch 之外且正下方為腿部或內襯者，直接無縫銜接下方色彩；
    # 若正下方為遠側部件 Leg_Far / Coat_InnerBack，同步套用 6d 同等 FAR_DIM 壓暗，確保 6d 後 0 色階斷層！）
    T_id=regions['torso'][3][0]
    legs=[sp.NAMES.index(n) for n in sp.NAMES if n.startswith('Leg')]
    under_ids=legs+[sp.NAMES.index(n) for n in sp.NAMES if 'Inner' in n or 'Under' in n]
    for y in (range(HEM_Y, 236) if not KEEP_3D_SKIRT else ()):   # 保留 3D 裙子時不做（否則會吃掉裙擺下緣）
        for x in range(240):
            if p[y,x]!=T_id: continue
            if warped_t[y,x,3]>0: continue
            below=[yy_b for yy_b in range(y+1, min(240, y+6)) if np.isin(p[yy_b,x], under_ids)]
            if below:
                b_y = below[0]
                col_b = fr[b_y, x, :3].astype(np.float32)
                b_name = sp.NAMES[p[b_y, x]]
                lum_b = float(col_b[0]*0.299 + col_b[1]*0.587 + col_b[2]*0.114)
                if lum_b >= 40.0 and ("Far" in b_name or "InnerBack" in b_name or "Coat_Under" in b_name):
                    col_b = col_b * sp.FAR_DIM + np.array([10.0, 6.0, 30.0]) * (1.0 - sp.FAR_DIM)
                fr[y, x, :3] = np.clip(col_b, 0, 255).astype(np.uint8)
    # 清掉裙擺接縫在部分影格露出的亮點／亮線（3D 裙子與腿的縫隙）
    # 設計上的絲襪破洞＝在一半以上影格都出現的膚色位置 → 保留；只在少數影格閃出來的 → 換成下方絲襪色
    body=[T_id]+legs+[sp.NAMES.index(n) for n in sp.NAMES if 'Inner' in n or 'Under' in n]
    rgbi=fr[...,:3].astype(int); lum=rgbi@np.array([299,587,114])//1000
    r_,g_,b_=rgbi[...,0],rgbi[...,1],rgbi[...,2]
    odd=((r_>140)&(r_-b_>30)) | ((lum>90)&(b_>=r_-5)&(np.abs(b_-r_)<30)&(np.abs(g_-r_)<30))   # 膚色 或 低彩度灰藍線
    band=np.zeros((240,240),bool); band[HEM_Y:HEM_Y+18]=True
    kill=odd&band&np.isin(p,body)&~DESIGN_HOLE
    for y,x in zip(*np.where(kill)):
        src=next((yy for yy in range(y+1,min(y+6,240)) if not odd[yy,x]),None)
        if src is not None: fr[y,x,:3]=fr[src,x,:3]
    res.append(fr)
Image.fromarray(np.concatenate(res,1)).save(OUT)
