"""Export real recorded RGB and causal control logs as a shareable video."""
import argparse,bisect,json,math,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from PIL import Image,ImageDraw,ImageFont
from Project2.prediction.src.recording_archive import verify_archive,sha256
from Project2.prediction.src.road_dashboard import overlay

FPS=59.7275

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('recording','output','ffmpeg','ffprobe'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();verified=verify_archive(a.recording)
    if not verified['passed']:raise ValueError('Archive verification failed')
    summary=json.loads((a.recording/'provenance/autodrive_summary.json').read_text(encoding='utf-8'))
    if summary['status']!='complete':raise ValueError('Expected a completed recorded run')
    speed_control=summary['source'].get('control_schema')=='speed_yaw_rate_v1'
    laps=summary['target_laps']
    rows=[json.loads(x) for x in (a.recording/'provenance/road_decisions.jsonl').read_text(encoding='utf-8').splitlines()]
    frames=[r['frame'] for r in rows];start=summary['lap_reports'][0]['start_frame'];end=summary['lap_reports'][-1]['end_frame']
    a.output.mkdir(parents=True,exist_ok=False)
    fonts={s:ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',s) for s in (18,20,23,28,36)}
    movie=a.output/('peach_three_laps.mp4' if laps==3 else 'peach_full_lap.mp4');log=a.output/'encode.log'
    args=[str(a.ffmpeg),'-hide_banner','-loglevel','warning','-f','rawvideo','-pixel_format','rgb24','-video_size','1280x720',
          '-framerate',str(FPS/2),'-i','pipe:0','-an','-c:v','libx264','-preset','fast','-crf','24','-pix_fmt','yuv420p','-movflags','+faststart',str(movie)]
    preview_frame=start+480;preview_saved=False
    with log.open('wb') as err:
        proc=subprocess.Popen(args,stdin=subprocess.PIPE,stderr=err,creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            for index,frame in enumerate(range(start,end,2)):
                d=rows[max(0,bisect.bisect_right(frames,frame)-1)]
                with Image.open(a.recording/'frames'/f'frame_{frame:09d}.png') as raw:game=overlay(raw,d)
                im=Image.new('RGB',(1280,720),'#0b1220');draw=ImageDraw.Draw(im)
                def text(x,y,value,size=20,color='#dce5f2'):draw.text((x,y),value,font=fonts[size],fill=color)
                text(32,22,'Peach Circuit · '+('视觉道路与速度协调控制' if speed_control else '早期 RGB 道路 + PD 高速控制'),36)
                text(34,78,'实际录制回放  /  游戏时间 1×  /  '+('道路识别 + 小地图预瞄 + 图像运动估计' if speed_control else '道路偏差 + 差分阻尼 / 持续 A 键加速'),20,'#9fb2cb')
                im.paste(game,(32,140));draw.rounded_rectangle((780,140,1248,620),radius=14,fill='#152238')
                elapsed=(frame-start)/FPS;lap=next(r['lap'] for r in summary['lap_reports'] if r['start_frame']<=frame<r['end_frame'])
                text(802,158,f'第 {lap} / {laps} 圈      已行驶 {elapsed:05.1f} 秒',28)
                text(802,206,'当前决策按键（每 4 帧更新）',20,'#9fb2cb')
                for x,name,bit in ((802,'A',1),(944,'左',32),(1086,'右',16)):
                    on=bool(d['mask']&bit)
                    draw.rounded_rectangle((x,244,x+124,296),radius=9,fill='#34d399' if on else '#293c55')
                    text(x+44,250,name,28,'#05271d' if on else '#9fb2cb')
                pid=d.get('pid',{});rate=d.get('rate_control',{});speed=pid.get('visual_speed_su_per_frame');target=pid.get('target_speed_su_per_frame')
                num=lambda v:'—' if v is None else f'{v:.0f}'
                deg=lambda v:'—' if v is None else f'{math.degrees(v)*FPS:+.1f}'
                if speed_control:
                    text(802,322,f'图像速度  {num(speed)}  /  目标 {num(target)} SU/帧',23)
                    text(802,363,f'A 键占空比  {pid.get("throttle_duty",0):.0%}',23)
                    text(802,408,f'目标转速  {deg(rate.get("desired_rate"))} °/秒',23)
                    text(802,449,f'观测转速  {deg(rate.get("measured_rate"))} °/秒',23)
                else:
                    signed=lambda v:'—' if v is None else f'{v:+.3f}'
                    text(802,322,f'速度遥测  {num(d.get("speed_raw"))}（原始值）',23)
                    text(802,363,f'PD 转向量 u   {signed(d.get("u"))}',23)
                    text(802,408,f'道路综合误差  {signed(d.get("error"))}',23)
                    text(802,449,f'误差变化  {signed(d.get("derivative"))}',23)
                modes={'speed_curve':'平滑道路 → 转速控制','speed_rgb':'RGB 道路 → 转速控制','hybrid_map':'小地图限时接管','hybrid_curve':'局部道路控制','hybrid_rgb':'当前 RGB 道路控制'}
                modes.update(fresh='当前道路 → PD 转向',held='短时沿用道路估计',lost_straight='道路丢失 / 直行')
                text(802,496,modes.get(d['mode'],d['mode']),23,'#fbbf24')
                text(802,542,f"实测 {summary['emulator_seconds']:.2f} 秒 · 草地 {summary['grass_frame_fraction']:.2%}",20,'#34d399')
                text(802,579,'绿灯表示已记录指令，不是人工操作',18,'#9fb2cb')
                draw.rounded_rectangle((32,642,1248,650),radius=4,fill='#293c55')
                draw.rounded_rectangle((32,642,32+max(8,int(1216*(frame-start)/(end-start))),650),radius=4,fill='#34d399')
                text(32,670,'已知赛道开发测试；RGB 与日志重绘叠加，非未来画面模型生成。',18,'#9fb2cb')
                if not preview_saved and frame>=preview_frame:im.save(a.output/'preview.png');preview_saved=True
                proc.stdin.write(im.tobytes())
                if index%600==0:print(f'Rendered {index} / {math.ceil((end-start)/2)} frames',flush=True)
        except BaseException:
            proc.kill();proc.wait();raise
        finally:proc.stdin.close()
        if proc.wait()!=0:raise RuntimeError('Video encoder failed; see encode.log')
    clip=a.output/'peach_one_lap_demo.mp4'
    subprocess.run([str(a.ffmpeg),'-hide_banner','-loglevel','error','-i',str(movie),'-t',str(summary['lap_reports'][0]['emulator_seconds']),
                    '-an','-c:v','libx264','-preset','fast','-crf','24','-pix_fmt','yuv420p','-movflags','+faststart',str(clip)],check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    metadata={}
    for path in (movie,clip):
        data=json.loads(subprocess.check_output([str(a.ffprobe),'-v','error','-show_streams','-show_format','-of','json',str(path)],creationflags=subprocess.CREATE_NO_WINDOW))
        stream=data['streams'][0]
        metadata[path.name]=dict(bytes=path.stat().st_size,sha256=sha256(path),duration=float(data['format']['duration']),codec=stream['codec_name'],width=stream['width'],height=stream['height'],pixel_format=stream['pix_fmt'],frame_rate=stream['avg_frame_rate'])
        subprocess.run([str(a.ffmpeg),'-v','error','-i',str(path),'-f','null','-'],check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    report=dict(source=str(a.recording),source_integrity_sha256=sha256(a.recording/'integrity.json'),archive=verified,
                frame_start=start,frame_end_exclusive=end,source_frame_step=2,source_fps=FPS,summary=summary,outputs=metadata,
                scope='Actual recorded RGB sampled every two emulator frames. Overlay uses the latest preceding logged decision (updated every four frames). Silent replay at game-time 1x, not a new drive or a desktop screen recording.')
    (a.output/'video_manifest.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(metadata,indent=2),flush=True)

if __name__=='__main__':main()
