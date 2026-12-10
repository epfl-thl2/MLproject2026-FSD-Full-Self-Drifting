"""Read-only live Tk dashboard, isolated from the emulator/control connection."""
import argparse
import base64
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from PIL import Image, ImageDraw

KEYS = [('A',1),('B',2),('←',32),('→',16),('↑',64),
        ('↓',128),('L',512),('R',256),('Start',8),('Select',4)]
ENDED = {'complete','incomplete','error'}


def command_text(command):
    if not command: return ''
    if not command.get('ready'): return '\nCommand：等待画面历史 / 道路不可见'
    names={'left':'左转','right':'右转','straight':'直行'}
    forecast=command.get('forecast')
    if not forecast: return '\nCommand：未来 1 秒内暂无高分转向提示'
    suffix='以上' if forecast['duration_censored'] else ''
    return (f"\n预告：{forecast['in_seconds']:.2f}s 后{names[forecast['command']]}，"
            f"持续 {forecast['duration_seconds']:.2f}s{suffix}（模型分数 {forecast['confidence']:.0%}）")


def keys_text(mask):
    return ' + '.join(name for name,bit in KEYS if int(mask or 0)&bit) or '无'


def active_mask(payload, stale=False):
    if stale or payload.get('status') in ENDED or payload.get('status')=='finishing':
        return 0
    return payload.get('decision',{}).get('mask',payload.get('actual_keys',0)) or 0


def overlay(rgb, decision):
    """Only show edges accepted by control, not rejected kart-mask endpoints."""
    im=rgb.convert('RGB').resize((720,480),Image.Resampling.NEAREST)
    draw=ImageDraw.Draw(im)
    perception=decision.get('perception',{})
    for row in perception.get('rows',[]):
        y=(row['y']+.5)*3
        for side in ('left','right'):
            if side in row:
                x=(row[side]+.5)*3
                draw.ellipse((x-3,y-3,x+3,y+3),fill='#43e9ff')
        x=row['centre']*3
        draw.ellipse((x-2,y-2,x+2,y+2),fill='white' if row['visibility']=='both' else '#ffbd59')
    target_y=perception.get('target_row')
    target=perception.get('control_target') or next((r for r in perception.get('rows',[]) if r['y']==target_y),None)
    if target and perception.get('fresh'):
        x,y=target['centre']*3,target_y*3
        draw.line((360,420,x,y),fill='#ffbd59',width=2)
        draw.ellipse((x-6,y-6,x+6,y+6),outline='#fff176',width=2)
    draw.line((360,420,360,477),fill='#ff717b',width=2)
    if perception.get('tracking'):
        # Local map is explanatory only; never clamp the tracker's actual state.
        draw.rectangle((510,290,718,478),fill='#101827',outline='#64748b')
        draw.text((518,296),'KART-RELATIVE GROUND',fill='#e2e8f0')
        origin=(614,465)
        draw.line((origin[0],320,*origin),fill='#475569')
        draw.line((520,origin[1],708,origin[1]),fill='#475569')
        map_rows=perception.get('map_rows',perception.get('rows',[]))
        # Equal scales on both axes; measured edges are separate from the ribbon.
        def project(point):
            return origin[0]+point[0]*.0025,origin[1]-point[1]*.0025
        def inside(point):return 514<point[0]<714 and 315<point[1]<472
        previous=None
        for r in map_rows:
            if 'ground_fwd' not in r:continue
            centre=project((r['ground_lat'],r['ground_fwd']))
            color='#c084fc' if r['age_frames']>0 else '#fbbf24'
            if 'curve_segment' in r:
                old=project((r['unsmoothed_ground_lat'],r['ground_fwd']))
                if inside(old):draw.ellipse((old[0]-1,old[1]-1,old[0]+1,old[1]+1),fill='#64748b')
                if previous is not None and previous.get('curve_segment')==r['curve_segment']:
                    a=project((previous['ground_lat'],previous['ground_fwd']))
                    if inside(a) and inside(centre):draw.line((*a,*centre),fill=color,width=2)
                    for side in ('left','right'):
                        a,b=project(previous['curve_'+side]),project(r['curve_'+side])
                        if inside(a) and inside(b):draw.line((*a,*b),fill='#365a72',width=1)
            for side in ('left','right'):
                if 'ground_'+side in r and r.get(side+'_age_frames')==0:
                    x,y=project(r['ground_'+side])
                    if inside((x,y)):draw.ellipse((x-2,y-2,x+2,y+2),fill='#43e9ff')
                elif side in r: # Raw sparse fallback: project an actual observation.
                    lat=r['ground_lat']+(r[side]-r['centre'])*r['ground_half_width']/r['half_width']
                    x,y=project((lat,r['ground_fwd']))
                    if inside((x,y)):draw.ellipse((x-2,y-2,x+2,y+2),fill='#43e9ff')
            x,y=centre
            if inside(centre):draw.ellipse((x-2,y-2,x+2,y+2),fill=color)
            previous=r
        draw.polygon([(614,454),(608,470),(620,470)],fill='#fb7185')
    mini=decision.get('minimap')
    if mini:
        draw.rectangle((2,285,200,478),fill='#101827',outline='#64748b')
        draw.text((8,291),'MINIMAP ROUTE',fill='#e2e8f0')
        def map_xy(p):return 20+p[0]*2.6,310+p[1]*2.6
        path=mini.get('course_path',[])
        if path:draw.line([map_xy(p) for p in path+[path[0]]],fill='#64748b',width=2)
        if mini.get('valid'):
            preview=[map_xy(p['map']) for p in mini['preview']]
            if len(preview)>1:draw.line(preview,fill='#fbbf24',width=3)
            x,y=map_xy(mini['position'])
            import math
            end=map_xy([mini['position'][0]+5*math.cos(mini['heading']),mini['position'][1]+5*math.sin(mini['heading'])])
            draw.line((x,y,*end),fill='#43e9ff',width=2)
            draw.ellipse((x-3,y-3,x+3,y+3),fill='#fb7185')
            if mini.get('target'):
                x,y=map_xy(mini['target']);draw.ellipse((x-3,y-3,x+3,y+3),outline='#fff176',width=2)
    return im


class DashboardPublisher:
    def __init__(self, directory):
        self.path=Path(directory)/'dashboard.json'
        self.last={}; self.last_write=0.
        self.publish('waiting',force=True)
        startup=None
        if os.name=='nt':
            startup=subprocess.STARTUPINFO()
            startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW
            startup.wShowWindow=5
        pythonw=Path(sys.executable).with_name('pythonw.exe')
        executable=str(pythonw) if pythonw.is_file() else sys.executable
        self.process=subprocess.Popen([executable,str(Path(__file__).resolve()),'--state',str(self.path)],
            stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,startupinfo=startup)

    def publish(self, status, state=None, decision=None, rgb=None, summary=None, force=False):
        if not force and time.monotonic()-self.last_write<.1:
            return
        data=dict(self.last,status=status,updated_at=time.time())
        if state is not None:
            data['state']={k:state.get(k) for k in ('frame','lap','cp','speed','terrainType','keys')}
            data['actual_keys']=state.get('keys')
        if decision is not None:
            data['decision']=decision
            # The RGB belongs to frame_before; readback keys belong to frame_after.
            data['image_frame']=decision['frame']
        if rgb is not None:
            buffer=io.BytesIO(); Image.fromarray(rgb).save(buffer,format='PNG')
            data['image_png']=base64.b64encode(buffer.getvalue()).decode('ascii')
        if summary is not None:
            data['summary']=summary
        temporary=self.path.with_suffix('.tmp')
        try:
            temporary.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False),encoding='utf-8')
            os.replace(temporary,self.path)
            self.last=data; self.last_write=time.monotonic()
        except OSError:
            # A viewer/read-sharing failure must never interrupt driving.
            pass


def run_viewer(path):
    import tkinter as tk
    from PIL import ImageTk
    bg,panel,fg,muted='#111827','#1e293b','#e5edf7','#9cacc2'
    root=tk.Tk(); root.title('Peach Circuit · 自动驾驶实时信息')
    root.configure(bg=bg); root.geometry('1060x800'); root.minsize(1060,780)
    def label(parent,text='',size=11,color=fg,**kwargs):
        return tk.Label(parent,text=text,bg=parent.cget('bg'),fg=color,
                        font=('Microsoft YaHei UI',size),**kwargs)
    title=label(root,'自动驾驶 · 等待连接',19,anchor='w'); title.pack(fill='x',padx=18,pady=(12,2))
    subtitle=label(root,'信息窗只负责显示；关闭此窗口不会中断驾驶。',10,muted,anchor='w')
    subtitle.pack(fill='x',padx=18,pady=(0,12))
    body=tk.Frame(root,bg=bg); body.pack(fill='both',expand=True,padx=18)
    left=tk.Frame(body,bg=bg); left.pack(side='left',anchor='n')
    canvas=tk.Canvas(left,width=720,height=480,bg='#080d17',highlightthickness=0); canvas.pack()
    canvas.create_text(360,240,text='正在自动进入 Peach Circuit…\n比赛开始后显示道路识别画面',
                       fill=muted,font=('Microsoft YaHei UI',16),justify='center')
    label(left,'青色：采用的路边   白点：双边中心   橙点：推断中心 / 前瞻目标',10,muted).pack(anchor='w',pady=(8,2))
    label(left,'红线：车辆中心   叠加图与右侧计算量来自同一决策帧',10,muted).pack(anchor='w')
    footer=label(left,'尚无驾驶决策',11,anchor='w',justify='left',wraplength=720)
    footer.pack(fill='x',pady=10)
    right=tk.Frame(body,bg=panel,padx=12,pady=10); right.pack(side='left',fill='both',expand=True,padx=(14,0))
    label(right,'本次按键指令 · 持续 4 帧',12,anchor='w').pack(fill='x')
    keybox=tk.Frame(right,bg=panel); keybox.pack(fill='x',pady=8)
    tiles={}
    for i,(name,bit) in enumerate(KEYS):
        tile=label(keybox,name,10,width=5,pady=5)
        tile.grid(row=i//5,column=i%5,padx=1,pady=2); tiles[bit]=tile
    readback=label(right,'回读按键：—',10,muted,anchor='w'); readback.pack(fill='x')
    meter=tk.Canvas(right,width=250,height=44,bg=panel,highlightthickness=0); meter.pack(pady=(12,2))
    values={}
    for name in ('转向量 u','横向偏移','前瞻偏移','中心线角度','误差变化','综合误差','置信度','感知状态','连续丢失','恢复模式','可见扫描行','比赛进度','地面 / 速度'):
        item=label(right,'—',10,anchor='w'); item.pack(fill='x',pady=3); values[name]=item
    payload={}; last_stamp=None; image_ref=None
    def fmt(value): return '—' if value is None else f'{value:+.3f}'
    def update():
        nonlocal payload,last_stamp,image_ref
        try:
            stamp=path.stat().st_mtime_ns
            if stamp!=last_stamp:
                current=json.loads(path.read_text(encoding='utf-8'))
                payload=current; last_stamp=stamp
                if current.get('image_png'):
                    rgb=Image.open(io.BytesIO(base64.b64decode(current['image_png'])))
                    image_ref=ImageTk.PhotoImage(overlay(rgb,current.get('decision',{})))
                    canvas.delete('all'); canvas.create_image(0,0,image=image_ref,anchor='nw')
        except (OSError,ValueError):
            pass
        status=payload.get('status','waiting'); d=payload.get('decision',{}); s=payload.get('state',{})
        stale=status not in ENDED and status!='finishing' and time.time()-payload.get('updated_at',time.time())>3
        target_laps=payload.get('summary',{}).get('target_laps',1)
        names={'waiting':'等待连接','menu':'自动选择赛道','driving':f'驾驶中 · 目标 {target_laps} 圈',
               'finishing':'已冲线，正在校验记录','complete':'已完成整场三圈比赛' if target_laps==3 else '已完成一圈',
               'incomplete':'本次运行未完成','error':'运行已停止'}
        title.configure(text='自动驾驶 · '+('数据暂未更新' if stale else names.get(status,status)))
        subtitle.configure(text=('已结束，保留最后一次决策供查看；按键灯已熄灭。' if status in ENDED else
                                 '仅显示，不干预驾驶。左为负，右为正；回读是动作执行后的模拟器按键。'))
        mask=active_mask(payload,stale)
        for bit,tile in tiles.items():
            tile.configure(bg='#34d399' if mask&bit else '#334155',fg='#06271e' if mask&bit else muted)
        readback.configure(text=('最后动作回读：' if status in ENDED else '动作后回读：')+keys_text(payload.get('actual_keys')))
        u=float(d.get('u',0)); meter.delete('all')
        meter.create_line(8,14,242,14,fill='#52647e',width=5)
        meter.create_line(125,14,125+110*max(-1,min(1,u)),14,fill='#fbbf24',width=7)
        meter.create_line(125,6,125,23,fill=fg)
        for x,text in ((8,'左 −1'),(112,'0'),(208,'右 +1')):
            meter.create_text(x,35,text=text,anchor='w',fill=muted,font=('Microsoft YaHei UI',9))
        rows=d.get('perception',{}).get('rows',[])
        both=sum(r['visibility']=='both' for r in rows)
        lap=d.get('lap',s.get('lap')); cp=d.get('cp',s.get('cp'))
        terrain=d.get('terrainType',s.get('terrainType')); speed=d.get('speed_raw',s.get('speed'))
        mode={'fresh':'新鲜识别','held':'沿用上次','lost_straight':'丢失 / 直行','learned_command':'学习模型控制','tracked_prediction':'道路历史预测',
              'minimap_guided':'小地图路线跟随','minimap_local_fallback':'局部视觉回退','minimap_lost':'定位不可用',
              'hybrid_curve':'局部平滑道路主控','hybrid_rgb':'当前 RGB 道路主控','hybrid_map':'小地图限时接管','hybrid_lost':'道路参考不可用',
              'speed_curve':'曲线 / 转弯速率控制','speed_rgb':'RGB / 转弯速率控制'}.get(d.get('mode'),d.get('mode','等待'))
        fields={'转向量 u':fmt(d.get('u')),'横向偏移':fmt(d.get('e_lat')),
            '前瞻偏移':fmt(d.get('target_offset')),'中心线角度':fmt(d.get('e_head'))+' rad',
            '误差变化':fmt(d.get('derivative')),'综合误差':fmt(d.get('error')),
            '置信度':f"{d.get('confidence',0):.0%}",'感知状态':mode,
            '连续丢失':str(d.get('consecutive_lost',0))+' 次决策',
            '恢复模式':'回到路面' if d.get('recovery') else '正常',
            '可见扫描行':f'双边 {both} / 单边 {len(rows)-both}',
            '比赛进度':f"{'起跑前' if lap is None or lap<0 else '第 '+str(lap+1)+' 圈'} · CP {cp}",
            '地面 / 速度':f"{'草地' if terrain==4 else '类型 '+str(terrain)} / {speed} (原始值)"}
        labels={}
        rate=d.get('rate_control',{})
        if rate.get('active'):
            import math
            labels={'转向量 u':'目标转速 / 上限','误差变化':'估计转速','综合误差':'目标 − 观测转速'}
            fields['误差变化']=f"{math.degrees(rate['estimated_rate'])*59.7275:+.1f} °/秒"
            measured=rate.get('measured_rate')
            fields['综合误差']='—' if measured is None else f"{math.degrees(rate['desired_rate']-measured)*59.7275:+.1f} °/秒"
        for key,value in fields.items(): values[key].configure(text=labels.get(key,key)+'  '+value)
        summary=payload.get('summary',{})
        if status in ENDED:
            seconds=summary.get('emulator_seconds')
            lap_times=' / '.join(f"{r['emulator_seconds']:.2f}s" for r in summary.get('lap_reports',[]))
            footer.configure(text=(f"{'完成三圈' if target_laps==3 else '完成一圈'}：{seconds:.2f} 秒   草地：{summary.get('grass_frame_fraction',0):.1%}"
                +(f"\n每圈：{lap_times}   冲线名次：{summary.get('finish_place','—')}" if target_laps==3 else '')
                if seconds is not None else '运行结束：'+str(summary.get('failure') or status)
                +(f"\n已验证 {sum(r['complete_lap'] for r in summary.get('lap_reports',[]))}/3 圈；每圈：{lap_times or '—'}" if target_laps==3 else '')))
        elif d:
            tracking=d.get('perception',{}).get('tracking')
            tracking_text=('\n道路跟踪：'+{'observed':'观测融合','predicted':'历史预测','unavailable':'不可用','raw_fallback':'当前观测回退','current_priority':'当前观测优先'}.get(tracking['mode'],tracking['mode'])
                           +f" · 历史 {tracking.get('target_age_frames',0):.0f} 帧 · 不确定尺度 {tracking.get('target_sigma_su',0):.0f} SU") if tracking else ''
            if tracking and tracking.get('curve',{}).get('enabled'):
                tracking_text+='\n曲线平滑：'+('仅用于 relative 显示' if d.get('minimap') else '曲线 PID 驾驶' if d.get('pid') else '控制候选' if tracking['curve'].get('control_enabled') else '仅用于 relative 显示')
            if d.get('pid'):
                pid=d['pid']
                tracking_text+=f" · P {pid.get('p',0):+.2f} / I {pid.get('i',0):+.2f} / D {pid.get('d',0):+.2f}"
                tracking_text+=' · '+('加速' if pid.get('accelerating') else '松油门')
                if 'throttle_duty' in pid:
                    target_speed=pid.get('target_speed_su_per_frame')
                    target_text=f'{target_speed:.0f}' if target_speed is not None else '—'
                    tracking_text+=f" · A 占空比 {pid['throttle_duty']:.0%} · 目标速度 {target_text} SU/帧"
            if d.get('minimap'):
                mini=d['minimap']
                if mini.get('valid'):
                    import math
                    turn=mini['preview_turn'];name='左弯' if turn<-.15 else '右弯' if turn>.15 else '近直线'
                    pid=d.get('pid',{});speed=pid.get('visual_speed_su_per_frame')
                    speed_text=f'{speed:.0f}' if speed is not None else '—'
                    tracking_text=(f"\n小地图进度 {mini['progress']:.0%} · 前方 {name} {abs(math.degrees(turn)):.0f}° · 标记年龄 {mini['marker_age_frames']} 帧"
                        +f"\n估计速度 {speed_text} / 目标 {pid.get('target_speed_su_per_frame',0):.0f} SU/帧 · A 占空比 {pid.get('throttle_duty',0):.0%}"
                        +('\n局部道路控制转向；小地图预告弯道 / 退化接管。当前：'+mode if d.get('fusion') else '\n黄线：前方参考路线；青线：估计朝向。局部 relative 图仅用于显示。'))
                else:tracking_text+='\n小地图：标记不可用，局部视觉回退'
            rate=d.get('rate_control',{})
            if rate.get('active'):
                import math
                actual=rate.get('measured_rate');actual_text=f'{math.degrees(actual)*59.7275:+.1f}' if actual is not None else '—'
                tracking_text+=f"\n转弯速率：目标 {math.degrees(rate['desired_rate'])*59.7275:+.1f} / 观测 {actual_text} °/秒 · 前瞻 {rate['lookahead']:.0f} SU"
            footer.configure(text=f"决策帧 {d['frame']} → {d['frame_after']}   指令：{keys_text(d['mask'])}\n"
                             f"回读帧 {s.get('frame')}   前瞻扫描行 y={d.get('perception',{}).get('target_row','—')}"
                             +command_text(d.get('command_forecast'))+tracking_text)
        root.after(100,update)
    update(); root.mainloop()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--state',type=Path,required=True)
    run_viewer(parser.parse_args().state)
