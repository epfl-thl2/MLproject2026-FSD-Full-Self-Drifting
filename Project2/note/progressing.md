# 24-11-26
1. 閸樼喎鐡欓幙宥勭稊鐎瑰本鍨氬ù瀣槸

# 25-11-26

## 娴犲﹥妫╃紓鏍у晸閻ㄥ嫪鍞惍?

1. 娣囶喗顒?`ReinforceLearning/src/automatic.py` 閻ㄥ嫯绂屾潪锕€濮╂担婊愮窗
   - 瀹革箒娴嗛妴浣稿礁鏉烆剚浠径宥勮礋閳ユ粌濮為柅?+ 閺傜懓鎮滈柨顔光偓婵勨偓?
   - 瀹革附绱撶粔姹団偓浣稿礁濠曞倻些閹垹顦叉稉琛♀偓婊冨闁?+ R + 閺傜懓鎮滈柨顔光偓婵勨偓?
   - 閸婃帟婧呴幁銏狀槻娑撹　鈧粈绗?+ 閸掔婧呴垾婵勨偓?
   - 鐠虹偨鈧線浜鹃崗鏋偓浣告瀮閸欘厹鈧焦娈忛崑婊勪划婢跺秳璐熼幐澶嬪瘹鐎规碍妞傞梹鎸庡瘻娴ｅ繈鈧?
   - `confirm()` 閹稿绮拋銈夋暛娴ｅ秳绻氶悾?Enter閿涘湙BA Start閿涘鈧?
   - 閺傛澘顤冮崗顒€绱戦惃?`focus_mgba()`閿涘奔绶甸崝鐘烘祰閻樿埖鈧礁澧犵亸鍡樐侀幏鐔锋珤閸掑洤娲栭崜宥呭酱閵?

2. 閺囧瓨鏌?`ReinforceLearning/src/test2.py`閿?
   - 缂佸牏顏潏鎾冲毉閸氬本顒為崘娆忓弳 `ReinforceLearning/log/telemetry_閺冨爼妫块幋?log`閵?
   - 濮ｅ繑顐奸崥顖氬З閺傛澘缂撻悪顒傜彌閺冦儱绻旈弬鍥︽閿涘苯鑻熼幍鎾冲祪閺堫剚顐奸弮銉ョ箶鐠侯垰绶為妴?
   - 娴滃搫浼愰柆銉︾ゴ閺嶁€冲櫙閻ㄥ嫰绮拋銈堫嚢閸欐牠妫块梾鏃€鏁兼稉?2 缁夋帪绱濋崡?0.5 Hz閵?

3. 閺囧瓨鏌?`ReinforceLearning/src/config.py`閿?
   - 婢х偛濮為弮銉ョ箶閻╊喖缍嶉妴涔eckpoint 閻╊喖缍嶉崪?mGBA 鐠у嘲顫愰悩鑸碘偓浣界熅瀵板嫨鈧?
   - 婢х偛濮為悽濠氭桨鐟欏倹绁撮崣鍌涙殶閿涙瓪FRAME_SIZE = (100, 100)`閵嗕梗FRAME_SKIP = 4`閵?
   - 婢х偛濮?mGBA 濞撳憡鍨欑粣妤€褰涢弽鍥暯閸栧綊鍘ら弶鈥叉閵?

4. 閹碘晛鐫?`ReinforceLearning/src/state_reader.lua` 閸?`observation.py` 閻ㄥ嫰鈧矮淇婇崡蹇氼唴閿?
   - `READ`閿涙俺顕伴崣鏍х暚閺佹挳浠村ù瀣彥閻撗佲偓?
   - `PING`閿涙碍顥呴弻?Lua 濡椼儲妲搁崥锔跨矝閼宠棄顦╅悶鍡楁嚒娴犮們鈧?
   - `SAVE`閿涙艾鐨㈣ぐ鎾冲 mGBA 閻樿埖鈧椒绻氱€涙ê鍩?`checkpoints/mgba_start.state`閵?
   - `LOAD`閿涙岸鍣搁弬鏉垮鏉炲€燁嚉閻樿埖鈧緤绱濋悽銊ょ艾閸氬海鐢昏箛顐︹偓?reset閵?
   - 婢х偛濮?`MKSC_ACK` 閸?`MKSC_ERR` 閸濆秴绨查弽鐓庣础閵?
   - `ObservationReader` 閺傛澘顤?`ping()`閵嗕梗save_state()`閵嗕梗load_state()`閵?

5. 閸?`observation.py` 娑擃厼顤冮崝鐘垫暰闂堛垽鍣伴梿鍡曠瑢妫板嫬顦╅悶鍡窗
   - `ScreenCapture`閿涙岸鈧俺绻?Windows GDI 閹搭亜褰?mGBA 鐎广垺鍩涢崠鐚寸礉娴兼ê鍘涚亸婵婄槸 `PrintWindow`閿涘苯銇戠拹銉︽閸ョ偤鈧偓閸掓澘鐫嗛獮?DC閵?
   - 閼奉亜濮╃憗浣瑰竴姒涙垼绔熼獮鏈电箽閹?GBA 閻?3:2 閻㈠娼板В鏂剧伐閵?
   - `rgb_to_gray()`閵嗕梗resize_nearest()`閵嗕梗max_frames()`閵?
   - `save_bmp()`閿涙矮绗夋笟婵婄 OpenCV/Pillow閿涘瞼娲块幒銉ょ箽鐎?BMP 娓氭稐姹夊銉︻梾閺屻儯鈧?

6. 閺傛澘顤?`ReinforceLearning/src/bridge_test.py`閿?
   - 閻劋绨宀冪槈 PING閵嗕線浠村ù瀣嚢閸欐牓鈧胶濮搁幀浣风箽鐎涙ǜ鈧胶鏁鹃棃銏″閸欐牕鎷伴悩鑸碘偓浣稿鏉炲鈧?
   - 姒涙顓婚幎鎾虫禈閸?`ReinforceLearning/log/capture_test.bmp`閵?

## 娴犲﹥妫╂潻娑滎攽閻ㄥ嫭绁寸拠?

1. 鐎瑰本鍨?`automatic.py` 閸斻劋缍旂紒鍕値娣囶喗顒滈敍娌梩est.py` 閻ㄥ嫯鍤滈崝銊﹀瘻闁款喖顦查弽绋跨毣閺堫亪鍣搁弬鐗堝⒔鐞涘被鈧?

2. 娴ｈ法鏁?`test2.py` 婢舵俺鐤嗙拋鏉跨秿闁儲绁撮獮璺侯嚠閻撗勭埗閹村繒鏁鹃棃顫窗
   - 鐟欏倸鐧傞弮銉ョ箶鐠佹澘缍嶉崚鏉垮闁喆鈧礁涔忛崣瀹犳祮閵嗕焦绱撶粔鏄忕翻閸忋儯鈧焦鎸掓晶?闂呮粎顣查悧鈹库偓浣藉磸閸︽澘鎷版径姘眽濮ｆ棁绂岀喊鐗堟寬閵?
   - 0.5 Hz 闁插洦鐗辨稉瀣厴婢剁喍绮?`keys` 娴ｅ秵甯洪惍浣界槕閸?A閵嗕竸+瀹革负鈧竸+閸欑偨鈧竸+R閵嗕竸+R+瀹革负鈧?
   - 闁俺绻?`speed`閵嗕梗cp`閵嗕梗lap`閵嗕梗hit`閵嗕梗terrainType`閵嗕梗place`閵嗕梗race_state` 缁涘鐡у▓鐢哥崣鐠囦胶濮搁幀浣稿綁閸栨牓鈧?

3. 閺屻儵妲勯崢鐔奉潗 Gym Retro 闂嗗棙鍨氶妴浣风稊閼板懓顔戦弬鍥ф嫲濞撳憡鍨欓弫鐗堝祦缁鐎风拠瀛樻閿涘瞼鈥樼拋銈呯摟濞堥潧鎯堟稊澶涚窗
   - `place` 娑?0閳?閿? 鐞涖劎銇氱粭顑跨閸氬稄绱? 鐞涖劎銇氱粭顒€鍙撻崥?閺堚偓閸氬簼绔撮崥宥冣偓?
   - `cp` 娴?0 瀵偓婵绱濆В蹇庨嚋 checkpoint 婢х偛濮?4閿涘本娓舵径褍鈧ジ娈㈢挧娑壕閸欐ê瀵查妴?
   - `isGoingBackwards` 娑?16 閹?24 閺冩儼銆冪粈鐑樻煙閸氭垿鏁婄拠顖ょ礉0 閹?8 鐞涖劎銇氬锝呯埗閵?
   - `race_state`閿?13 娑撳搫顦挎禍鐑樼槷鐠ф稏鈧?15 娑?Time Trial閵?17 娑?Time Trial 缂佹挻娼妴? 娑撳搫顦挎禍鐑樼槷鐠ф稓绮ㄩ弶鐔稿灗闂堢偞鐦挧娑氬Ц閹降鈧?1 娑撹櫣甯虹€硅埖娓堕崥搴濈瑬閸忔湹绮€佃澧滈崸鍥у嚒鐎瑰矁绂岄妴?
   - `terrainType` 韫囧懘銆忕紒鎾虫値 `courseType` 閸掋倖鏌囬敍? 鐞涖劎銇氱捄瀹犵┈閵嗕礁鍩炴潪锔藉灗濠曞倻些閸斻劋缍旈敍灞肩瑝閺勵垱娅橀柅姘勾闂堫潿鈧?

4. 鐎瑰本鍨氭禒銉ょ瑓閼奉亜濮╁Λ鈧弻銉窗
   - `py_compile` 缂傛牞鐦?`observation.py`閵嗕梗config.py`閵嗕梗automatic.py`閵嗕梗test2.py`閵嗕梗enviroment.py`閵嗕梗reward.py`閵?
   - `python test2.py --prepare-only` 閸欘垱顒滅敮鎼佸櫢閺傛壆鏁撻幋?`state_reader.lua`閵?
   - 娴ｈ法鏁ゅΟ鈩冨珯 TCP 鐎靛湱顏ù瀣槸 `PING / SAVE / LOAD / READ`閿涘矁顕Ч鍌滅椽閸欐灚鈧竸CK 閸滃矂鏁婄拠顖氭惙鎼存棁袙閺嬫劖顒滅敮鎼炩偓?
   - 娴ｈ法鏁ら崥鍫熷灇閸ユ儳鍎氬ù瀣槸閻忔澘瀹虫潪顒佸床閵?00鑴?00 缂傗晜鏂侀妴浣疯⒈鐢?max 閸?BMP 閸愭瑥娴橀妴?
   - `ScreenCapture` 閼宠姤鐏囨稉?mGBA 缁愭褰涢獮鎯拌泲闁碍鍩呴崶鍙ュ敩閻浇鐭惧鍕剁幢瑜版挸澧犻懛顏勫З濞村鐦悳顖氼暔閺勵垶娼禍銈勭鞍濡楀矂娼伴敍灞惧閸掓壆娈戦弰顖溾敄閻х晫鏁鹃棃顫礉閻喎鐤勫〒鍛婂灆閻㈠娼版禒宥夋付閸︺劎鏁ら幋閿嬵攽闂堛垽鐛欑拠浣碘偓?

## 娴犲﹥妫╃€瑰本鍨氶惃鍕敶鐎?

1. 娴滃搫浼愰柆銉︾ゴ鐟欏倹绁撮柧鎹愮熅瀹歌尙绮℃宀冪槈閸欘垳鏁ら敍宀€骞囬張?RAM 鐎涙顔岀搾鍏呬簰閺€顖涘瘮 reward閵嗕龚one 閸滃矁鐨熺拠鏇樷偓?
2. mGBA 閳?Python 闁矮淇婃禒搴樷偓婊冨涧鐠囧浠村ù瀣р偓婵囧⒖鐏炴洑璐熼垾婊堜淮濞?+ 閻樿埖鈧椒绻氱€?閸旂姾娴囬垾婵勨偓?
3. 瀹告彃鍙挎径?100鑴?00 閻忔澘瀹抽悽濠氭桨闁插洭娉﹂崪宀勵暕婢跺嫮鎮婇惃鍕敩閻礁鐔€绾偓閵?
4. 绾喛顓婚崥搴ｇ敾 DQN 闁插洨鏁ら悽濠氭桨鏉堟挸鍙嗛敍宀勪淮濞村褰ч悽銊ょ艾 reward閵嗕龚one 閸滃本妫╄箛妞尖偓?

## 鐏忔碍婀€瑰本鍨?

1. 鐏忔碍婀崷銊ф埂鐎圭偘姘︽禍鎺擃攽闂堛垹鐣幋?`bridge_test.py` 閻?SAVE閵嗕俯OAD 閸?BMP 閻㈠娼版宀冪槈閵?
2. 鐏忔碍婀€圭偤妾悽鐔稿灇閺堝鏅ラ惃?`checkpoints/mgba_start.state`閵?
3. 鐏忔碍婀幎濠勬暰闂堛垼顫囧ù瀣ㄢ偓涔篹ward 閸?done 閹恒儴绻?`environment.step`閵?
4. 鐏忔碍婀鈧慨瀣椽閸?DQN 閻?`agent.py`閵嗕梗train.py` 閸?`evaluate.py`閵?

## 娑撳绔村?

1. 閸?mGBA 娑擃厽濡搁崡鈥茬鏉烇附鏂侀崷銊唲缂佸啳鎹ｉ悙鐧哥礉鏉╂劘顢?`bridge_test.py`閵?
2. 濡偓閺?`capture_test.bmp` 閺勵垰鎯佹稉铏规埂鐎圭偞鐖堕幋蹇曟暰闂堫澁绱濈涵顔款吇 state 娣囨繂鐡ㄩ崪灞藉鏉炶姤鍨氶崝鐔粹偓?
3. preflight 闁俺绻冮崥搴礉娣囶喗鏁?`enviroment.py`閿涘苯鐤勯悳鏉跨暚閺佸娈?`reset/step` 閹恒儱褰涢妴?

# 26-11-26

## mGBA 閻樿埖鈧礁鎷伴悽濠氭桨 preflight

1. 鐎圭偤妾潻鎰攽 `bridge_test.py`閿涘矂鐛欑拠?mGBA 閳?Python 閸涙垝鎶ら柧鎹愮熅閿?
   - `PING` 閹存劕濮涢妴?
   - `SAVE` 閹存劕濮涢敍宀€鏁撻幋?`checkpoints/mgba_start.state`閵?
   - `LOAD` 閹存劕濮涢敍灞藉鏉炶棄鎮?`frame` 閸?`time` 闁垝绮犳穱婵嗙摠閻愬湱鎴风紒顓炲綁閸栨牓鈧?
   - `generation` 婵绮撴稉?0閿涘苯娲滄稉?`loadStateFile()` 娑撳秷袝閸?reset callback閿涙稑鎮楃紒?reset 韫囧懘銆忛弰鎯х础鐠嬪啰鏁?`reward.reset()`閿涘奔绗夐懗鎴掔贩鐠?generation閵?

2. 缁楊兛绔村▎鈥茬箽鐎涙ɑ妞傛潪锕佺箷濞屸剝婀佺搾濠呯箖鐠х柉绐囩痪鍖＄窗
   - HUD 閺勫墽銇?`Lap 1/3`閿涘奔绲鹃崘鍛摠 `lap=2005`閵?
   - 鐠囧瓨妲?`lap` 閸︺劏绉烘潻鍥崳鐠烘垹鍤庨崜宥呯毣閺堫亜鍨垫慨瀣閵?
   - 鏉╂瑤閲?state 娑撳秷鍏樻担婊€璐熺拋顓犵矊鐠ч鍋ｉ妴?

3. 鐡掑﹨绻冪挧鐤獓缁惧灝鎮楅柌宥嗘煀娣囨繂鐡ㄩ敍?
   - `lap=0`閵嗕梗cp=0`閵嗕梗race_state=113`閵嗕梗place=7`閵?
   - state 婢堆冪毈娑?`78322` 鐎涙濡敍瀛睞VE/LOAD 閸у洦顒滅敮鎼炩偓?
   - 鏉╂瑨鐦夐弰?`lap=0` 閹靛秷銆冪粈铏诡儑娑撯偓閸﹀牊顒滈崷銊ㄧ箻鐞涘被鈧?

4. 绾喛顓?Windows GDI 閹搭亜褰?mGBA 鐎广垺鍩涢崠鐑樻閸欘亜绶遍崚鏉夸箯娑撳﹨顫楃仦鈧柈銊ф暰闂堫潿鈧?
   - 閺€鍦暏 mGBA 閸樼喓鏁?`emu:screenshot()`閿涘本鍩呴崶鎯ф槀鐎甸晲璐?`240鑴?60`閵?
   - 閸樼喓鏁撻悽濠氭桨閸愬秶缂夐弨鎯у煂 `100鑴?00`閿涘苯鐣弫?HUD閵嗕浇绂岄柆鎾虫嫲鐏忓繐婀撮崶楣冨厴閼虫垝绻氶悾娆嶁偓?

## 閺堫剝鐤嗛弬鏉款杻閸滃奔鎱ㄩ弨鍦畱娴狅絿鐖?

1. `state_reader.lua` / `observation.py`閿?
   - 閺傛澘顤?`SHOT` 閸涙垝鎶ら敍宀冪殶閻?`emu:screenshot()`閵?
   - `ObservationReader` 閺傛澘顤?`read_screenshot()`閵嗕梗capture_rgb()`閵嗕梗capture_gray()`閵?
   - 娣囨繄鏆€ GDI `ScreenCapture` 娴ｆ粈璐熼崥搴ｇ敾閸欘垵鍏橀惃鍕彥闁喐鍩呴崶鐐煙濡楀牞绱濇担鍡氼唲缂佸啴绮拋銈勫▏閻劌甯悽鐔稿焻閸ュ彞绻氱拠浣诡劀绾喗鈧佲偓?
   - 鐠佸墽鐤嗛幋顏勬禈娑撳瓨妞傜捄顖氱窞 `ReinforceLearning/tmp/mgba_frame.png`閵?

2. `bridge_test.py`閿?
   - 閺傛澘顤冮張澶嬫櫏閻?active 鐠х柉绐囬悩鑸碘偓浣诡梾閺屻儻绱癭lap=0, cp=0, race_state=113/115`閵?
   - 閺傛澘顤?`--prestart` 濡€崇础閿涘瞼鏁ゆ禍搴♀偓鎺曨吀閺冩湹瀵掗悘顖氬娣囨繂鐡ㄩ崗顒€閽╃挧鐤獓閻樿埖鈧降鈧?
   - prestart 閸掋倕鐣炬担璺ㄦ暏 `race_state=117, speed<100, time<500`閵?
   - 娣囨繂鐡ㄩ崜宥呭讲缁涘绶熼張鈧径?`--wait-start` 缁夋帪绱辨稉宥嗗姬鐡掕櫕娼禒鑸垫姒涙顓婚幏鎺旂卜鐟曞棛娲?state閵?

3. `config.py`閿?
   - `ACTION_FRAMES` 娴?12 閺€閫涜礋 4閿涘苯濮╂担婊冨枀缁涙牠顣堕悳鍥╁ 15 Hz閵?
   - `MODE` 閺€閫涜礋 `Race`閵?
   - `FINISH_RACE_STATES=(117,4)`閿涘畭ABORT_RACE_STATES=()`閵?
   - 濞夈劑鍣撮弰搴ｂ€?`lap` 閸?`place` 闁姤妲?0-based閵?
   - 濞夈劑鍣撮弰搴ｂ€?`terrainType=7` 閸欘垵鍏樼悰銊с仛鐠哄疇绌妴浣稿煘鏉烇附鍨ㄥ鍌溞╅妴?

4. `observation.py`閿?
   - `race_progress()` 閺€閫涜礋 `lap * checkpoint_span + cp`閵?
   - 閺€顖涘瘮 `lap=0/1/2/3`閿涘奔绗夐崘宥夋晩鐠囶垰婀寸憰浣圭湴 `lap>=1`閵?

5. `reward.py`閿?
   - `best_lap` 閸掓繂顫愰崐鍏兼暭娑?0閵?
   - `lap_reward()` 閺€顖涘瘮 0-based 閸﹀牊鏆熼妴?
   - 鐎瑰矁绂岄弮鏈电窗鐠佲€冲弳閺堚偓閸氬簼绔村▎陇绻冪痪璺ㄦ畱 lap reward閿涘苯鍟€閸欑姴濮?finish reward閵?

6. `enviroment.py`閿?
   - 閺傛澘顤?`connect()`閿涙艾鎯庨崝銊ф磧閸氼兙鈧胶鏁撻幋?Lua 閼存碍婀伴獮鍓佺搼瀵?mGBA 鏉╃偞甯撮妴?
   - `reset()` 閺€閫涜礋閸旂姾娴?`mgba_start.state`閿涘瞼鐡戝鍛箒閺佸牊鐦挧娑氬Ц閹緤绱濋幎鎾冲絿娑撱倕鎶氶獮鎯扮箲閸?`100鑴?00` 閻忔澘瀹崇憴鍌涚ゴ閵?
   - `step(action_index)` 閹笛嗩攽 4 鐢冨З娴ｆ粣绱濈拠璇插絿闁儲绁撮敍宀冾吀缁?reward/done閿涘本濮勯崣鏍暰闂堫澁绱濋獮鎯扮箲閸ョ儑绱?

```text
observation, reward, terminated, truncated, info
```

   - `info` 娑擃厼瀵橀崥顐㈢暚閺佹挳浠村ù瀣ㄢ偓浣稿З娴ｆ粌鎮曢崪?reward components閵?
   - 閸樼喐娈忛崑婊嗗綅閸?TRY AGAIN 闁槒绶穱婵堟殌娑?`reset_via_menu()`閵?
   - 閺傛澘顤?`close()`閵?

7. `test.py`閿?
   - 閼奉亜濮╅懣婊冨礋濞村鐦弨鍦暏 `reset_via_menu()`閵?
   - 閹靛濮╅崝銊ょ稊濞村鐦弨鍦暏 `hold()`閿涘矂浼╅崗宥堫嚖鐠嬪啰鏁ら弬鎵畱鐠侇厾绮?`step()`閵?

8. 閺傛澘顤?`environment_test.py`閿?
   - 閻劋绨惇鐔风杽濞村鐦?`reset()`閵嗕梗step()`閵嗕购eward閵嗕胶鏁鹃棃銏ｎ潎濞村鎷?done閵?
   - 姒涙顓婚幍褑顢?5 濞嗏€冲闁喎濮╂担婧库偓?

## 閺堫剝鐤嗗ù瀣槸缂佹挻鐏?

1. Python 闂堟瑦鈧焦顥呴弻銉窗
   - `config.py`閵嗕梗observation.py`閵嗕梗reward.py`閵嗕梗enviroment.py`閵嗕梗test.py`閵嗕梗environment_test.py`閵嗕梗bridge_test.py` 閸忋劑鍎撮柅姘崇箖 `py_compile`閵?

2. 娴ｈ法鏁ゅΟ鈩冨珯 reader 濞村鐦?`reset/step`閿?
   - reset 鏉╂柨娲?`(100,100)` 鐟欏倹绁撮妴?
   - step 鏉╂柨娲?`(100,100)` 鐟欏倹绁撮妴涔篹ward 閸滃苯鐣弫?info閵?
   - 閸斻劋缍旈幐浣虹敾閺冨爼妫跨痪锔胯礋 `4 / 59.7275 = 0.067 s`閵?

3. 娴ｈ法鏁ら崥鍫熷灇闁儲绁村ù瀣槸 reward閿?
   - lap 0 閳?cp 4閿涙rogress reward 娑?4閿涘本妞傞梻瀛樺劦缂冩氨瀹?-0.05閿涘本鈧?reward 缁?3.95閵?
   - 鏉╂稑鍙嗘稉瀣╃閸﹀牞绱皃rogress +25閵嗕勾ap +5閿涘本鈧?reward 缁?29.95閵?
   - 鐎瑰矁绂岄敍姝璦p reward + finish reward閿涘本鈧?reward 娑?35.0閵?

4. 鐎圭偤妾潻鎰攽 `environment_test.py --steps 5 --action 1`閿?
   - `Initial observation` 娑?`(100,100)`閿涘苯鍎氱槐鐘哄瘱閸?0閳?55閵?
   - 5 濮濄儱娼庨幋鎰鏉╂柨娲栭弬鎷岊潎濞村鎷?reward閵?
   - `speed` 娴?363 娑撳﹤宕岄崚?405閵?
   - 5 濮?reward 缁撅缚璐?-0.055 閸?-0.023閿涘畭done/trunc=False`閵?
   - reward 娑撻缚绀嬮惃鍕斧閸ョ姵妲告潻娆庣濞堜絻绻曞▽鈩冩箒闁俺绻?checkpoint閿涘奔瀵岀憰浣稿涧閺堝妞傞梻瀛樺劦缂冩哎鈧?

## 瑜版挸澧犲鑼叀闂傤噣顣?

1. 瑜版挸澧?`mgba_start.state` 閺勵垳顑囨稉鈧崷鍫濆嚒缂佸繗绐囨禍鍡欏 31 缁夋帇鈧梗place=7`閿涘牏顑囬崗顐㈡倳閿涘娈戦悩鑸碘偓浣碘偓?
   - 閸欘垯浜掓径宥囧箛閿涘奔绲炬稉宥夆偓鍌氭値娴ｆ粈璐熼崗顒€閽╃拋顓犵矊鐠ч鍋ｉ妴?
   - 闂団偓鐟曚焦鏁奸悽?`--prestart` 閸︺劌鈧帟顓搁弮鏈靛瘨閻忣垰澧犻柌宥嗘煀娣囨繂鐡ㄩ妴?

2. prestart state 濮ｅ繑顐?reset 闁垝绱扮粵澶婄窡閸婃帟顓搁弮鍓佺波閺夌噦绱濈拋顓犵矊闁喎瀹虫导姘槷 active state 閹鳖潿鈧?
   - 鏉╂瑦妲搁崗顒€閽╃挧鐤獓閸滃矁顔勭紒鍐╂櫏閻滃洣绠ｉ梻瀵告畱閸欐牞鍨楅妴?
   - 閸氬海鐢婚崣顖欎簰閸氬本妞傛穱婵堟殌 active 娑?prestart 娑撱倓鍞?state閿涘本瀵滅€圭偤鐛欓棁鈧憰渚€鈧瀚ㄩ妴?

3. 閺傛壆娈?`prestart` 濡€崇础鐏忔碍婀€瑰本鍨氶惇鐔风杽娣囨繂鐡ㄦ宀冪槈閵?

4. 瑜版挸澧?DQN 鏉╂ɑ鐥呴張澶婄磻婵鐤勯悳鑸偓?

## GitHub 娴犳挸绨遍崥灞绢劄

1. 瀹告彃鐨?`Project2` 娑擃參娅?ROM閵嗕焦膩閹风喎娅掗妴涔?sav`閵嗕梗Windows.zip`閵嗕胶绱︾€涙ǜ鈧焦妫╄箛妞尖偓浣界殶鐠囨洘鍩呴崶淇扁偓涔eckpoint 閸滃苯寮懓?save data 婢舵牜娈?29 娑擃亝鏋冩禒鏈电瑐娴肩姴鍩岀拠鍓р柤娴犳挸绨遍惃?`Project2/` 閻╊喖缍嶉妴?
2. 鐎电懓绨查幓鎰唉娑?`2018a4c Add Mario Kart mGBA RL development files`閵?
3. 26 閺冦儲鏌婃晶鐐垫畱 `enviroment.py`閵嗕梗reward.py`閵嗕梗bridge_test.py`閵嗕梗environment_test.py` 缁涘鏁奸崝銊ф窗閸撳秷绻曞▽鈩冩箒閸愬秵顐奸幓鎰唉閸滃本甯归柅浣碘偓?

## 娑撳绔村?

1. 鏉╂劘顢?`bridge_test.py --prestart`閿涘苯婀禍顔句紖閸撳秳绻氱€涙ɑ鏌婇惃鍕彆楠炲疇鎹ｇ捄?state閵?
2. 闁插秵鏌婃潻鎰攽 `environment_test.py`閿涘瞼鈥樼拋?prestart state 閼崇晫绮℃潻鍥р偓鎺曨吀閺冭泛鑻熸潻娑樺弳閺堝鏅ュВ鏃囩閵?
3. prestart 妤犲矁鐦夐柅姘崇箖閸氬函绱濋弴瀛樻煀 GitHub 娴犳挸绨遍妴?
4. 瀵偓婵鐤勯悳?`agent.py`閵嗕梗train.py` 閸?`evaluate.py`閿涘苯鍘涚拋顓犵矊閸楁洝绂岄柆鎾崇唨缁?DQN閵?

## 闂冭埖顔?A 閺€璺虹啲閹崵绮?

### prestart 閸掋倕鐣剧拫鍐槸

1. 缁楊兛绔村▎鈥插▏閻?GDI 閹舵挸娴橀弮璺哄涧瀵版鍩屽〒鍛婂灆瀹革缚绗傜憴鎺戠湰闁煉绱濆鍙夋暭娑?mGBA 閸樼喓鏁?`emu:screenshot()`閿涘瞼骞囬崷銊旂€规艾绶遍崚鏉跨暚閺?`240鑴?60` 閻㈠娼伴妴?

2. 閸撳秴鍤戝▎?prestart 娣囨繂鐡ㄧ拠顖涘Ω閺嗗倸浠犻懣婊冨礋鐎涙绻橀崢浼欑礉閸樼喎娲滈弰顖涙畯閸嬫粏褰嶉崡鏇炴嫲閸婃帟顓搁弮鍫曟▉濞堢數娈戦柈銊ュ瀻闁儲绁撮崐濂告姜鐢摜娴夋导纭风窗
   - 閺嗗倸浠犻崪灞解偓鎺曨吀閺冨爼鍏橀崣顖濆厴閸戣櫣骞?`speed=0`閿?
   - `lap` 閸︺劏绉烘潻鍥崳鐠烘垹鍤庨崜宥夊厴閸欘垵鍏橀弰?`2005`閿?
   - `race_state` 閸欘垵鍏樻稉?113 閹?117閿?
   - 閺嗗倸浠犻弮?`terrainType` 閸欘垵鍏樺鑼病閺?2閿?
   - 閸ョ姵顒濋崣顏嗘箙閸楁洖鎶氶柆銉︾ゴ閺冪姵纭堕崣顖炴浆閸栧搫鍨庨妴?

3. 閺堚偓缂佸牓鍣伴悽銊ㄧ箾缂侇厼鎶氶崚銈嗘焽閿?
   - 閺嗗倸浠犻懣婊冨礋閻?`time` 娣囨繃瀵旀稉宥呭綁閿?
   - 闁瀚?`TRY AGAIN` 閸?`time` 瀵偓婵顤冮梹鍖＄幢
   - prestart 閸掋倕鐣剧憰浣圭湴 `speed<100`閵嗕梗0<time<500`閵嗕梗lap=0/閺堫亜鍨垫慨瀣`閿涘奔绗栬ぐ鎾冲 `time > previous.time`閵?

4. `bridge_test.py` 閻滄澘婀导姘Ω閺佺繝閲滅粵澶婄窡鏉╁洨鈻奸崘娆忓弳 `ReinforceLearning/log/bridge_*.log`閿涘苯瀵橀幏顒婄窗
   - Pause/menu baseline閿?
   - 濮ｅ繑顐?Waiting 閺嶉攱婀伴敍?
   - Before閿?
   - SAVE閵嗕讣HOT閵嗕俯OAD閿?
   - After閵?

5. 閹存劕濮涙穱婵嗙摠閻ㄥ嫬鍙曢獮瀹犳崳鐠?state閿?

```text
frame=20570
speed=0
cp=0
lap=2005
place=7
race_state=113
terrainType=2
time=5
track=35
```

鐎电懓绨查惃?`capture_test.bmp` 閺勫墽銇氶惃鍕Ц鐠х柉绐囬弽鐓庢嫲閸婃帟顓搁弮鍓佹暰闂堫澁绱滺UD 娑?`Lap 1/3`閵嗕梗Time 0'00"16`閿涘奔绗夐弰顖涙畯閸嬫粏褰嶉崡鏇樷偓?

6. 瑜版挸澧?`mgba_start.state` 婢堆冪毈缁撅缚璐?`78965` 鐎涙濡敍灞炬Ц閺傛壆娈?prestart state閵?

### environment reset/step 娣囶喗顒?

1. 閺堚偓閸?`reset()` 娴兼氨鐡戝?`lap=0`閿涘奔绲?prestart state 閻?`lap=2005`閿涘苯鑻熸稉?reset 娑撳秳绱版稉璇插З闊晜琛ラ梻顭掔礉閹碘偓娴犮儴婧呭姝岀箼閸嬫粌婀挧鐤獓缁惧灝鎮楅敍灞炬付缂佸牐绉撮弮韬测偓?

2. 閻滄澘婀?`reset()` 閻ㄥ嫯顢戞稉鐑樻暭娑撶尨绱?
   - 閸旂姾娴?`mgba_start.state`閿?
   - 鐠囪褰?prestart 闁儲绁撮敍?
   - 鏉╂柨娲栫挧鐤獓閸?閸婃帟顓搁弮鍓佹暰闂堛垼顫囧ù瀣剁幢
   - 娑撳秷顩﹀Ч鍌氭躬 reset 閸愬懎鐣幋鎰崳濮濄儻绱?
   - 閻喐顒滅挧閿嬵劄閻㈠崬鎮楃紒?`step()` 閹笛嗩攽閵?

3. `step()` 閻滄澘婀担璺ㄦ暏閸欘垶鍘ょ純顔炬畱 `action_seconds`閿?
   - 姒涙顓?`config.ACTION_SECONDS=0.2`閿?
   - 閸欘垶鈧俺绻?`MarioKartEnvironment(action_seconds=...)` 鐠佸墽鐤嗛敍?
   - `environment_test.py` 閺€顖涘瘮 `--hold-seconds`閵?

4. 5 濮濄儳鐓ù瀣槸閺囨儳鍤悳甯窗

```text
time=36 閳?121
speed=4 閳?20
lap=2005
```

鏉╂瑥鑻熸稉宥嗘Ц閻滎垰顣ㄦ径杈Е閿涘矁鈧本妲搁崐鎺曨吀閺冭泛鐨婚張顏嗙波閺夌喆鈧倸顤冮崝鐘插З娴ｆ粈绻氶幐浣规闂傛潙鎮楅敍宀€鏁ら幋宄扮杽濞村鈥樼拋銈堟簠鏉堝棜鍏樻径鐔告閺勬崘鎹ｅ銉ｂ偓?

5. 瑜版挸澧?`environment_test.py` 瀹告煡鐛欑拠渚婄窗

```text
observation shape=(100,100)
reward 閸欘垵绻戦崶?
terminated / truncated 閸欘垵绻戦崶?
speed / lap / cp / time 閸欘垵顕伴崣?
```

### 瑜版挸澧犻梼鑸殿唽 A 缂佹捁顔?

闂冭埖顔?A 閻ㄥ嫬绨崇仦鍌炴懠鐠侯垰鍑＄紒蹇撶唨閺堫剙鐣幋鎰剁窗

1. mGBA 閳?Python 閻ㄥ嫯绻涢幒銉ｂ偓渚€浠村ù瀣嚢閸欐牕鎷伴崨鎴掓姢閸濆秴绨查崣顖滄暏閿?
2. state 娣囨繂鐡?閸旂姾娴囬崣顖滄暏閿?
3. 閸樼喓鏁撻悽濠氭桨閹搭亜娴橀崪?`100鑴?00` 閻忔澘瀹崇憴鍌涚ゴ閸欘垳鏁ら敍?
4. prestart 閸忣剙閽╃挧鐤獓閻樿埖鈧礁褰查悽顭掔幢
5. `reset` 閼宠棄娲栭崚鎷屾崳鐠烘垵澧犻悩鑸碘偓渚婄幢
6. `step` 閼宠姤澧界悰灞藉З娴ｆ粌鑻熸潻鏂挎礀 `observation/reward/terminated/truncated/info`閿?
7. reward 閻?progress閵嗕勾ap閵嗕公inish閵嗕簚all閵嗕辜errain閵嗕攻ackwards閵嗕辜ime閵嗕够tuck 閸掑棝鍣哄鑼病閹恒儱鍙嗛敍?
8. 閸斻劋缍旀穱婵囧瘮閺冨爼妫垮鎻掑讲閹稿绁寸拠鏇㈡付鐟曚浇鐨熼弫娣偓?

闂冭埖顔?A 娴犲秵婀€瑰本鍨氶惃鍕敶鐎圭櫢绱?

1. 鏉╂ɑ鐥呴張澶婄暚閹存劖鏆ｉ崷鐑樼槷鐠ф稓楠囬崚顐ゆ畱闂€鎸庢闂傚菙鐎规碍鈧勭ゴ鐠囨洩绱?
2. 鏉╂ɑ鐥呴張澶婄暚閹存劕顦块崷?finish閵嗕够tuck閵嗕礁顦婚柈?reset 閸滃苯绱撶敮鍝ュЦ閹胶娈戠化鑽ょ埠閹勭ゴ鐠囨洩绱?
3. 瑜版挸澧犻幋顏勬禈娴ｈ法鏁?PNG 閺傚洣娆㈤敍宀勨偓姘繆閸?I/O 瀵偓闁库偓鏉堝啫銇囬敍灞惧付閸掑爼顣堕悳鍥︾矝閸欐妾洪崚璁圭幢
4. DQN閵嗕浇顔勭紒鍐ㄦ儕閻滎垰鎷扮拠鍕強缁嬪绨亸姘弓瀵偓婵鈧?

### 娴狅絿鐖滅€光剝鐓￠幓鎰仛

閸氬海鐢绘径鏍劥濡€崇€风€光剝鐓?`ReinforceLearning/src` 閺冭绱濆楦款唴闁插秶鍋ｅΛ鈧弻銉窗

1. `enviroment.py` 閻ㄥ嫭鏋冩禒璺烘倳閹风厧鍟撻崪?`_wait_for_active()` 闁鏆€閺傝纭堕敍?
2. `reset()` 閹恒儱褰?prestart `lap=2005` 閻ㄥ嫯绔熼悾灞炬Ц閸氾缚璐熸０鍕埂閿?
3. `race_state=4/117` 閸︺劍娈忛崑婊冩嫲鐎瑰矁绂岄弮璺哄讲閼充粙鍣搁崣鐙呯幢
4. `ACTION_SECONDS=0.2` 娑撳氦顔戦弬鍥╂窗閺?4 鐢?`閳?.067s` 閻ㄥ嫭娼堢悰鈽呯幢
5. `reward.py` 閻?lap=3 鐎瑰矁绂岄妴涔碼p=0 鐠у嘲顫愰崪?finish reward 閺勵垰鎯侀柌宥咁槻閿?
6. `ScreenCapture` GDI 瀹歌弓绗夐弰顖濐唲缂佸啴绮拋銈堢熅瀵板嫸绱濋弰顖氭儊闂団偓鐟曚椒绻氶悾娆欑幢
7. `TELEMETRY_VERIFIED=False` 閺勵垰鎯佹惔鏂挎躬閺堫剝鐤嗘径姘箑濞村鐦崥搴㈡暭娑?True閿?
8. `info["reason"]` 閸︺劍顒滅敮?step 娑擃參鈧艾鐖舵稉?None閿涘本妲搁崥锕傛付鐟曚礁顤冮崝?`"racing"` 閸樼喎娲滈妴?

### 閺傛澘顤冮弬鍥ㄣ€?

瀹稿弶鏌婃晶?`note/Reward.md`閿涘矁顔囪ぐ鏇炵秼閸撳秴顨涢崝鍗炲毐閺佹壆娈戦幀璇插彆瀵繈鈧焦娼堥柌宥冣偓涔eckpoint閵嗕勾ap閵嗕公inish閵嗕胶顫幘鐐偓浣告勾瑜邦潿鈧線鈧棜顢戦妴浣规闂傛番鈧礁宕辨担蹇嬧偓浣界Т閺冭泛鎷板鑼叀闂勬劕鍩楅妴?

### 娑撳绔撮梼鑸殿唽

闂冭埖顔?A 鐎瑰本鍨氶崥搴ょ箻閸忋儵妯佸▓?B閿?

1. 鐎圭偟骞?`agent.py` 閻?DQN 缂冩垹绮堕妴浣虹病妤犲苯娲栭弨鎯ф嫲閻╊喗鐖ｇ純鎴犵捕閿?
2. 鐎圭偟骞?`train.py` 閻?episode 瀵邦亞骞嗛妴涔猵silon 閹恒垻鍌ㄩ妴浣规）韫囨鎷?checkpoint閿?
3. 鐎圭偟骞?`evaluate.py` 閻ㄥ嫮瀚粩瀣槑娴煎府绱?
4. 閸忓牐顔勭紒?Peach Circuit 閸楁洝绂岄柆鎿勭幢
5. 鐠侇厾绮屾潏鎾冲弳娴ｈ法鏁?100鑴?00 閻忔澘瀹抽悽濠氭桨閿涘矂浠村ù瀣涧閻劋绨?reward閵嗕龚one 閸滃矁鐨熺拠鏇樷偓?

### 闂冭埖顔?A 鐎光剝鐓℃穱顔碱槻

閺堫剝鐤嗘潻娑楃濮濄儲顥呴弻銉ょ啊 `ReinforceLearning/src`閿涘苯鐣幋鎰簰娑撳鎱ㄦ径宥忕窗

1. `reward.py` 閻?finished 閸掋倕鐣炬晶鐐插 `lap == TOTAL_LAPS` 閺夆€叉閿涘矂浼╅崗宥嗘畯閸嬫粏褰嶉崡鏇犳畱 `race_state=117` 鐞氼偉顕ら崚銈勮礋鐎瑰矁绂岄妴?
2. `bridge_test.py` 閸︺劋绻氱€?prestart/active state 閺冭泛鎮撻弮璺哄晸閸?`mgba_start.json` 閸忓啯鏆熼幑顔衡偓?
3. `enviroment.py` 閸︺劌濮炴潪?state 閸氬孩顥呴弻銉ュ帗閺佺増宓佹稉顓犳畱 `track/lap/cp/place/race_state`閿涘瞼濮搁幀浣风瑝閸栧綊鍘ら弮鑸靛珕缂?reset閵?
4. 閸掔娀娅庡鑼病娑撳秴鍟€娴ｈ法鏁ゆ稉鏂剧窗闁挎瑨顕ょ粵澶婄窡 `lap=0` 閻?`_wait_for_active()` 閸滃瞼娴夐崗鍐茬埗闁插繈鈧?
5. 娣囶喗顒?`config.py` 妞ゅ爼鍎存禒宥呭晸閻偓 Time Trial 閻ㄥ嫭妫拠瀛樻閵?
6. `test2.py` 閻ㄥ嫮鐣濆ú浣规）韫囨顢戞晶鐐插 `courseType` 閸滃矂娴傞崺?`place`閿涘奔绌舵禍搴℃倵缂侇厽鐗庨崙鍡愨偓?
7. 濡偓閺屻儲妞傞崣鎴犲箛 `test2.py` 閺嶇厧绱℃穱顔芥暭瀵洖鍙嗙紓鈺勭箻闁挎瑨顕ら敍灞藉嚒娣囶喖顦查妴?
8. `automatic.py`閵嗕梗bridge_test.py`閵嗕梗config.py`閵嗕梗enviroment.py`閵嗕梗environment_test.py`閵嗕梗observation.py`閵嗕梗reward.py`閵嗕梗test.py`閵嗕梗test2.py` 閸忋劑鍎撮柌宥嗘煀闁俺绻?`py_compile`閵?
9. 娴ｈ法鏁ら崥鍫熷灇闁儲绁存宀冪槈閿?
   - `lap=2005, race_state=117` 娑撳秳绱伴崘宥埿曢崣?finish閿?
   - `lap=3, race_state=4` 娴兼碍顒滅敮姝岀箲閸?terminated閿?
   - 閸忓啯鏆熼幑顔煎爱闁板秵妞?reset 閹存劕濮涢敍灞藉帗閺佺増宓佹稉宥呭爱闁板秵妞傞幎娑樺毉闁挎瑨顕ら妴?
10. `start_time_trial()` 閺堫亜鐤勯悳鐗堟閺€閫涜礋閺勫海鈥橀幎娑樺毉 `NotImplementedError`閿涘矂浼╅崗宥堢殶閻劌鎮楅棃娆撶帛閺冪姴濮╂担婧库偓?

瑜版挸澧?`checkpoints/mgba_start.json` 瀹稿弶鐗撮幑顔藉灇閸旂喍绻氱€涙娈?prestart 閺佺増宓侀崚娑樼紦閿涘矁顔囪ぐ鏇窗

```text
kind=prestart
track=35
lap=2005
cp=0
place=7
race_state=113
terrainType=2
time=5
```

### 闂冭埖顔?A smoke test 鐎瑰本鍨?

1. 娴ｈ法鏁ら崣鍌涙殶閿?

```text
python environment_test.py --steps 60 --action 1 --hold-seconds 0.25
```

2. 濞村鐦紒鎾寸亯閿?
   - 閹存劕濮涢崝鐘烘祰 prestart state閿?
   - state 閸忓啯鏆熼幑顔界墡妤犲矂鈧俺绻冮敍?
   - 閸婃帟顓搁弮鑸殿劀鐢摜绮ㄩ弶鐕傜幢
   - 鏉烇箒绶犻懗钘夘檮閸氭垵澧犵挧閿嬵劄楠炶埖瀵旂紒顓☆攽妞硅绱?
   - observation閵嗕辜elemetry閵嗕购eward 閸?done 閹恒儱褰涢崸鍥︾箽閹镐焦顒滅敮闈╃幢
   - 閻劍鍩涚涵顔款吇閺堫剝鐤?smoke test 濞屸剝婀侀崣鎴犲箛闂傤噣顣介妴?

3. 闂冭埖顔?A 閼疯櫕顒濈€瑰本鍨氶敍灞界秼閸撳秶骞嗘晶鍐ㄥ讲娴犮儰缍旀稉?DQN 鐠侇厾绮岄惃鍕唨绾偓閹恒儱褰涢妴?

4. 娑撳绔撮梼鑸殿唽娑撴椽妯佸▓?B閿?
   - 鐎圭偟骞?`agent.py` 閻?DQN閿?
   - 鐎圭偟骞?`train.py`閿?
   - 鐎圭偟骞?`evaluate.py`閿?
   - 妫ｆ牕鍘涢崷?Peach Circuit 閸楁洝绂岄柆鎾诡唲缂佸啫鐔€缁炬寧膩閸ㄥ鈧?

### 婵傛牕濮抽崙鑺ユ殶鐠併劏顔戞稉搴″嚒鐎圭偞鏌︽穱顔芥暭

1. 閸﹀牊鏆熸總鏍уС閺€閫涜礋闁劕婀€闁帒顤冮敍?

```text
lap 0 閳?1閿?5.25
lap 1 閳?2閿?5.50
lap 2 閳?3閿?5.75
```

鐎圭偟骞囨稉顓濆▏閻?`鍗?5.0 + 0.25 鑴?k)`閿涘本鏁幐浣圭槷鐠ф稓绮ㄩ弶鐔告娑撯偓濞喡ゆ硶鐡掑﹤顦块崷鍫熸闁劕婀€鐞涖儱褰傞妴?

2. 閺傛澘顤冮柌鎴濈婵傛牕濮抽敍?

```text
coin_reward = 0.1 鑴?max(0, coins_t - coins_{t-1})
```

闁叉垵绔甸崙蹇撶毌閺冩湹绗夋０婵嗩樆婢跺嫮缍掗敍宀勪缉閸忓秴鎷扮喊鐗堟寬閹晝缍掗柌宥咁槻閿涙硜eset 閸氬酣鍣搁弬鏉跨紦缁斿鍣剧敮?baseline閵?

3. `backwards` 閺嗗倷绗夋穱顔芥暭閵嗗倸缍嬮崜宥呭涧绾喛顓婚敍?
   - `isGoingBackwards` 閻ㄥ嫯顫囧ù瀣偓闂磋礋 0閵?閵?6閵?4閿?
   - 閸椾礁鍙氭潻娑樺煑娑?`0x00/0x08/0x10/0x18`閿涘本娲块崓蹇庤⒈娑擃亜绔风亸鏂剧秴閼板奔绗夐弰顖濈箾缂侇叀顫楁惔锔肩幢
   - 鐠佺儤鏋冮崣顏囶嚛閺?16/24 鐞涖劎銇氶弬鐟版倻闁挎瑨顕ら敍?/8 鐞涖劎銇氬锝呯埗閿?
   - `0x10` 娴ｅ秴顕惔鏃€鏌熼崥鎴︽晩鐠囶垽绱漙0x08` 娴ｅ秴婀稉銈囩矋娑擃參鍏橀崙铏瑰箛娴ｅ棜顕㈡稊澶嬫弓閻儻绱?
   - 鐏忔碍婀拠浣规 24 濮?16 閳ユ粍娲块崣宥呮倻閳ユ繐绱濋崶鐘愁劃闂団偓鐟曚礁鍘涚涵顔款吇鏉╂瑤琚辨稉顏勨偓鍏兼Ц閸氾箑褰ч弰顖氬瀻缁鍞惍浣碘偓?

4. `Reward.md`閵嗕梗Presentation.md` 閸?reward 濞村鐦鎻掓倱濮濄儲娲块弬鑸偓?

### backwards 妤傛﹢顣堕弮銉ョ箶閸掑棙鐎?

1. 娴ｈ法鏁?`backwards_test.py --seconds 120` 鐠佹澘缍嶉敍灞界杽闂勫懓骞忓?342 娑擃亝鐗遍張顒婄礉缁?39.9 缁夋帇鈧?
2. 閻劍鍩涢崜宥呭磹濞堜絻绻樼悰灞肩啊瀹革箒娴?360鎺?閸滃苯褰告潪?360鎺抽妴?
3. `isGoingBackwards` 鏉╃偟鐢婚崠鐑橆唽閿?
   - 0閿涙氨瀹?0閳?3.0 缁夋帪绱?
   - 16閿涙氨瀹?13.1閳?4.6 缁夋帪绱濆锕佹祮楠炴儼绻橀崗銉ㄥ磸閸﹀府绱?
   - 8閿涙氨瀹?14.7閳?8.1 缁夋帪绱濋崶鐐插煂闁捁鐭鹃獮鍓佹埛缂侇叀顢戞す璁圭幢
   - 24閿涙氨瀹?18.2閳?9.8 缁夋帪绱濋崣瀹犳祮閸旂娀鈧喎鑻熸潻娑樺弳閼藉婀撮敍?
   - 8/24 閸︺劌褰告潪顒€銇囬崷鍫滆厬娴溿倖娴涢敍?
   - 8閿涙氨瀹?22.8閳?5.1 缁夋帪绱?
   - 24閿涙氨瀹?35.3閳?9.9 缁夋帪绱濋弮鐘冲瘻闁款喖鑻熼崑婊冩躬閼藉婀撮妴?
4. 閹搭亜娴樼紒鎾寸亯閿?
   - `back=0` 濞屸剝婀?`REVERSE` 鐠€锕€鎲￠敍?
   - `back=8`閵嗕梗16`閵嗕梗24` 闁棄褰查懗鑺ユ▔缁€?`REVERSE` 閹?Lakitu 鐠€锕€鎲￠妴?
5. 缂佹捁顔戦敍?
   - 鐠佺儤鏋冩稉顓涒偓? 濮濓絽鐖堕妴?6/24 闁挎瑨顕ら垾婵堟畱閸掑棛琚稉宥堝喕娴犮儴袙闁插﹥婀板▎鈩冨焻閸ユ拝绱?
   - 0x00/0x08/0x10/0x18 閺囨潙鍎氭稉銈勯嚋鐢啫鐨垫担宥堚偓灞肩瑝閺勵垵绻涚紒顓☆潡鎼达讣绱?
   - 閸掓繃顒為崑鍥啎 `0x10` 閺勵垶鈧棗鎮滈弽鍥х箶閿涘畭0x08` 閸欘垵鍏樻稉?Lakitu/鐠€锕€鎲￠弰鍓с仛閺堝鍙ч敍灞肩稻鐏忔碍婀涵顔款吇閵?
6. `backwards_test.py` 瀹告彃顤冮崝?`place`閵嗕梗lakituOnScreen`閵嗕梗coins` 閸?`hit` 鐎涙顔岄敍灞肩瑓娑撯偓濞喡ゎ唶瑜版洖褰叉禒銉╃崣鐠囦浇顕氶崑鍥啎閵?
7. 妞ゅ湱娲伴崘鍐茬暰瑜版挸澧犳禒宥嗗瘻鐠佺儤鏋冮崣锝呯窞婢跺嫮鎮?reward閿?
   - 0/8 鐟欏棔璐熼弬鐟版倻濮濓絽鐖堕敍?
   - 16/24 鐟欏棔璐熼弬鐟版倻闁挎瑨顕ら敍?
   - 16/24 闁垝濞囬悽?`-0.5 / 缁夋妶閿涘奔绗夐崑姘崇箾缂侇厺绨╁▎鈩冨劦缂冩熬绱?
   - 閹搭亜娴樻稉顓犳畱瀵倸鐖堕幓鎰仛娣囨繄鏆€娑撳搫鎮楃紒顓犵埡缁岃绱濇稉宥嗘暭閸欐ê缍嬮崜宥咁殯閸斾究鈧?

### 婵傛牕濮崇憴鍕灟閺堚偓缂佸牏鈥樼拋?

閺堫剝鐤嗘總鏍уС閸戣姤鏆熼張鈧紒鍫ュ櫚閻㈩煉绱?

1. 閸﹀牊鏆熸總鏍уС闁劕婀€闁帒顤冮敍?

```text
lap 0 閳?1閿?5.25
lap 1 閳?2閿?5.50
lap 2 閳?3閿?5.75
```

2. 闁叉垵绔垫總鏍уС閿?

```text
coin_reward = 0.1 鑴?max(0, coins_t - coins_{t-1})
```

3. `backwards` 閹稿甯慨瀣啈閺傚洤顦╅悶鍡窗

```text
0/8   閳?閺傜懓鎮滃锝呯埗閿?
16/24 閳?閺傜懓鎮滈柨娆掝嚖閿?0.5 / 缁?
```

16 閸?24 娴ｈ法鏁ら惄绋挎倱閹晝缍掗敍灞肩瑝鐏?0閳?閳?6閳?4 鐟欙綁鍣存稉楦跨箾缂侇厼寮介崥鎴犫柤鎼达讣绱濇稊鐔剁瑝娴ｈ法鏁ゆ禍灞绢偧閸旂姵娼堥妴?

4. 瀹告煡鈧俺绻冨ù瀣槸閿?

```text
back=0  閳?0.0
back=8  閳?0.0
back=16 閳?-0.5
back=24 閳?-0.5
lap 闁劕婀€婵傛牕濮抽崚鍡楀焼娑?5.25 / 5.50 / 5.75
闁叉垵绔垫晶鐐插 1 婵傛牕濮?+0.1
```

5. 妤傛﹢顣堕幋顏勬禈闁?`back=8` 閸嬭泛鐨甸崙铏瑰箛 `REVERSE`/Lakitu 閹绘劗銇氶惃鍕箛鐠炩€茬矝娣囨繄鏆€閸?`progressing.md` 閸?`backwards_test.py` 娑擃叏绱濇担婊€璐熼崥搴ｇ敾鐎涙顔岄惍鏃傗敀鐠у嫭鏋￠敍灞肩稻娑撳秵鏁奸崣妯虹秼閸撳秴顨涢崝杈潐閸掓瑣鈧?

### Phase B閿涙QN 娴狅絿鐖滄銊︾仸

1. 閺傛澘顤?`agent.py`閿?
   - `QNetwork`閿涙俺绶崗銉ュ礋闁岸浜鹃崢鐔烘晸 `240鑴?60` 閻忔澘瀹抽崶鎾呯礉閺佹壆绮嶈ぐ銏㈠Ц娑?`(160,240)`閿?
   - 娑撳鐪伴崡椋幮?+ 閸忋劏绻涢幒?Q 婢惰揪绱?
   - `ReplayBuffer`閿涙矮浜?uint8 鐎涙ê鍋嶉悩鑸碘偓浣告嫲娑撳绔撮悩鑸碘偓渚婄幢
   - `DQNAgent`閿涙瓱psilon-greedy閵嗕胶娲伴弽鍥╃秹缂佹嚎鈧笭uber loss閵嗕焦顫惔锕侇梿閸擃亗鈧竸dam 閸?checkpoint閿?
   - `load_policy()`閿涙矮绶电拠鍕強閸旂姾娴?greedy policy閵?

2. 閺傛澘顤?`train.py`閿?
   - 鏉╃偞甯?mGBA 閻滎垰顣ㄩ敍?
   - 濮ｅ繋閲?episode 娴ｈ法鏁?prestart state reset閿?
   - 鐠佹澘缍?step/episode JSONL 閺冦儱绻旈敍?
   - 娣囨繂鐡?`dqn_latest.pt` 閸?`dqn_best.pt`閿?
   - 閺€顖涘瘮 resume閵嗕浇顔曟径鍥モ偓涔ffer閵嗕攻atch閵嗕礁顒熸稊鐘靛芳閵嗕礁濮╂担婊€绻氶幐浣规闂傛潙鎷?timesteps 闁板秶鐤嗛妴?

3. 閺傛澘顤?`evaluate.py`閿?
   - 閸旂姾娴?checkpoint閿?
   - 娴ｈ法鏁?greedy action閿?
   - 鏉堟挸鍤?episode reward閵嗕焦顒為弫鑸偓涔碼p閵嗕恭p閵嗕垢lace閿?
   - 鏉堟挸鍤?evaluation JSONL 閺冦儱绻旈妴?

4. 闁板秶鐤嗛弴瀛樻煀閿?
   - `TRAINING["features_dim"]=512`閿?
   - `CONTROL_HZ=2`閿涘畭ACTION_SECONDS=0.5`閿涘瞼瀹崇粵澶夌艾 30 娑?0fps鐢嶇幢`TRAINING["action_seconds"]` 娴ｈ法鏁ら崥灞肩閸婄》绱?
   - buffer 姒涙顓?`10000`閿涘本甯堕崚璺哄蓟娴犺棄甯悽?240鑴?60 閻樿埖鈧胶娈戦崘鍛摠閸楃姷鏁ら敍?
   - checkpoint 閸?log 闂傛挳娈ф潻娑樺弳闁板秶鐤嗛妴?

5. 瀹告彃鐣幋鎰ゴ鐠囨洩绱?
   - CNN 閸撳秴鎮滄潏鎾冲毉瑜般垻濮稿锝団€橀敍?
   - ReplayBuffer 闁插洦鐗遍崪?DQN 閺囧瓨鏌婇崣顖涘⒔鐞涘矉绱?
   - CPU 閸?CUDA 閸撳秴鎮?鐠侇厾绮岄崸鍥у讲鏉╂劘顢戦敍?
   - checkpoint 娣囨繂鐡?閸旂姾娴囬崪?`load_policy()` 閸欘垵绻嶇悰宀嬬幢
   - 娴ｈ法鏁?FakeEnv 濞村鐦禍?`train.py` 閻?step/episode 瀵邦亞骞嗛妴浣规）韫囨鎷?best/latest checkpoint閿?
   - 娴ｈ法鏁?FakeEnv 濞村鐦禍?`evaluate.py` 閻?greedy evaluation閵?

6. 瑜版挸澧犵亸姘弓鏉╂稖顢戦惇鐔风杽 mGBA 闂€鎸庢闂傜顔勭紒鍐跨幢娑撳绔村銉ュ帥閸嬫氨鐓拋顓犵矊 smoke test閵?

### 鐠侇厾绮岄柊宥囩枂閸滃奔澶嶉弮鑸垫瀮娴犺埖绔婚悶?

1. 鐟欏倹绁存潏鎾冲弳閺€閫涜礋閸樼喓鏁?`240鑴?60`閿涘瞼缍夌紒婊勬殶缂佸嫬鑸伴悩鏈佃礋 `(160,240)`閵?
2. ReplayBuffer 閺嗗倹妞傞梽宥勮礋 `10000`閿涘本甯堕崚璺哄蓟娴犺棄甯悽鐔哄Ц閹胶娈戦崘鍛摠閸楃姷鏁ら妴?
3. 閹貉冨煑缁涙牜鏆愰柌鍥╂暏娣囨繂鐣ч惃?2 Hz閿?

```text
CONTROL_HZ = 2
ACTION_SECONDS = 0.5
ACTION_FRAMES = 30
```

4. `train.py` 閸?`evaluate.py` 姒涙顓婚崷銊х波閺夌喎鎮楀〒鍛倞 `ReinforceLearning/tmp/mgba_frame*.png`閵?
5. 闂団偓鐟曚椒绻氶悾娆掔殶鐠囨洖娴橀崓蹇旀閸欘垰濮?`--keep-temp-images`閵?

### 閸斻劋缍旈幐浣虹敾閺冨爼妫跨粋缁樻殠閸栨牔绗?speed reward

1. 閹貉冨煑妫版垹宸奸弨閫涜礋 4 Hz閿?

```text
CONTROL_HZ = 4
CONTROL_SECONDS = 0.25
```

2. DQN 閺堚偓缂佸牆濮╂担婊呪敄闂傜繝璐?18 娑擃亞顬囬弫锝呭З娴ｆ粣绱濆鑼╅梽?coast 閸?brake閿?

```text
6 娑擃亜濮╂担婊呯矋閸?鑴?閸╄櫣顢呭锝勭秴 (0.2, 0.4, 0.5) 缁?
閸旂娀鈧?閸婃帟婧呯€圭偤妾弮鍫曟毐 = 閸╄櫣顢呭锝勭秴 鑴?1.2
```

閸斻劋缍旂紒鍕値閿?

```text
accelerate
turn_left
turn_right
reverse
drift_left
drift_right
```

缁便垹绱╂い鍝勭碍娑撹　鈧粌濮╂担婊呯矋閸氬牅绱崗鍫涒偓浣瑰瘮缂侇厽妞傞梻瀛橆偧娑斿鈧縿鈧倷绶ユ俊鍌︾窗

```text
0 accelerate/0.24
1 accelerate/0.48
2 accelerate/0.6
3 turn_left/0.2
4 turn_left/0.4
5 turn_left/0.5
```

3. 閹恒垻鍌ㄥВ鏂剧伐娴?0.3 閹绘劙鐝崚?0.8閿涘矂浼╅崗宥囩叚鐠侇厾绮屾稉顓＄箖閺冣晛褰夐幋?greedy閵?

4. reward 閺傛澘顤冮弬鐟版倻闁喎瀹虫い鐧哥窗

```text
normalized_speed = clamp(speed / 1200, 0, 2)
direction = +1 for isGoingBackwards 0/8
            -1 for isGoingBackwards 16/24
speed_reward = 0.1 鑴?direction 鑴?normalized_speed 鑴?seconds
```

5. 缂冩垹绮堕崪宀冪翻閸忋儻绱?

   - 鏉堟挸鍙嗛崢鐔烘晸 `240鑴?60` 閻忔澘瀹崇敮褝绱?
   - 娑撳鐪伴崡椋幮濋崥搴㈠复 Flatten閵嗕俯inear 512閵嗕俯inear 18閿?
   - 閺冪姵鐫滈崠鏍モ偓浣规￥ Dropout閿?
   - 鏉堟挸鍤?18 娑?Q-value閵?

6. 閺?8/24 閸斻劋缍?checkpoint 闁垝绗夐懗鐣屾埛缂侇厾鏁ゆ禍搴㈡煀閻?18 閸斻劋缍旈悳顖氼暔閿涙稖鐦庢导鎷屽壖閺堫剙鍑℃晶鐐插閸斻劋缍旈弫浼村櫤閵嗕焦瀵旂紒顓熸闂傛番鈧礁鈧秶宸奸崪灞藉З娴ｆ粎绮嶉崥鍫燁梾閺屻儯鈧?

7. 瀹告煡鈧俺绻冨ù瀣槸閿?
   - 18 娑擃亜濮╂担婊呭偍瀵洝袙閻焦顒滅涵顕嗙幢
   - speed reward 濮濓絽鐖堕弬鐟版倻娑撶儤顒滈妴渚€鏁婄拠顖涙煙閸氭垳璐熺拹鐕傜幢
   - 閸樼喓鏁?240鑴?60 鏉堟挸鍙嗛惃鍕秹缂佹粌澧犻崥鎴濇嫲 GPU DQN 閺囧瓨鏌婇崣顖滄暏閿?
   - 鐠侇厾绮?鐠囧嫪鍙婇懘姘拱闁俺绻冪紓鏍槯閵?

### 婵傛牕濮抽妴涔獀aluate 閸滃苯鍨垫慨?state 閺囧瓨鏌?

1. 瑜版挸澧犻柨娆掝嚖閺傜懓鎮滈幆鈺冪稈閿?

```text
backwards      -0.5 閳?-2.5 / 缁?
wrong speed    -0.1 閳?-0.5 鑴?normalized_speed / 缁?
normal speed    娣囨繄鏆€ +0.1 鑴?normalized_speed / 缁?
```

2. `evaluate.py` 瀹稿弶娲块弬甯窗
   - 閺嶏繝鐛?checkpoint 閻?action count 閺勵垰鎯佺粵澶夌艾瑜版挸澧?8閿?
   - 濮ｅ繋绔村銉ュ晸閸?action_index閵嗕工ction閵嗕龚uration閵嗕购eward閵嗕辜elemetry 閸?loop_hz閿?
   - 濮ｅ繐鐪紒鐔活吀 action distribution 閸?max cp閿?
   - 姒涙顓荤拠鍕強閸氬孩绔婚悶鍡曡厬闂?PNG閵?

3. Reference 閻?Gym Retro state 鐠侯垳鍤庣亸婵婄槸閸氬簼绱扮€佃壈鍤у畷鈺傜皾閿涘奔绗夐柌鍥╂暏閿?
   - 閺傚洣娆㈤張顒冮煩閺?gzip 閸樺缂夐悩鑸碘偓渚婄幢
   - 鐟欙絽甯囬崥搴°仈闁劎婀呯挧閿嬫降缁鎶€ mGBA state閿涘奔绲剧€圭偤妾崝鐘烘祰娑撳秴褰查棃鐙呯幢
   - 娑撳秴鍟€娴ｈ法鏁?Reference 閸掓繂顫愰悩鑸碘偓浣碘偓?

4. 閺堚偓缂佸牅绗夋潻浣盒╅崚?Time Trial閿涘瞼鎴风紒顓濆▏閻劎骞囬張?Race prestart state閵?

5. 閺傛澘顤冮柌宥咁槻閸斻劋缍旈幆鈺冪稈閿?
   - 鏉╃偟鐢婚柅澶嬪閸氬奔绔撮弬鐟版倻閻ㄥ嫯娴嗛崥鎴炲灗濠曞倻些閸斻劋缍旈弮鑸靛⒏ `-0.2 / step`閿?
   - `turn_left 閳?drift_left` 閹?`turn_right 閳?drift_right` 娑旂喍绱扮憴锕€褰傞敍?
   - 鏉╃偟鐢婚崝鐘烩偓鐔剁瑝閹碉綇绱?
   - 閸斻劋缍旈幐浣虹敾閺冨爼妫块崣妯哄娑撳秳绱扮紒鏇＄箖鐠囥儲鍎电純姘モ偓?

6. 鐠侇厾绮岄弮銉ョ箶閺傛澘顤?`episode_return` 閸滃瞼鐤拋?`episode_components`閵嗗倻顫幘鐐扮矝閻掕泛褰ч崷銊ょ皑娴犺泛褰傞悽鐔告閹碉絼绔村▎?`-10`閿涘奔绲剧槐顖濐吀閺冦儱绻旀导姘瘮缂侇厽妯夌粈铏诡潾閹剧偞鈧粯宕径鎲嬬礉闁灝鍘ら幎濠傚礋濮?reward 閸ョ偛鍩岄幒銉ㄧ箮0鐠囶垵顓绘稉鐑樻殻娴ｆ挸褰夋總濮愨偓?

7. 閺冄呮畱 8 閸斻劋缍?checkpoint 瀹歌尙些閸斻劌鍩岄敍?

```text
checkpoints/legacy_8action/
```

娣囨繄鏆€閻劋绨崶鐐寸泊閹存牕顕В鏃撶礉娴ｅ棙鏌婄拋顓犵矊娑撳秳绱扮拠璇插絿鐎瑰啩婊戦敍娑楃瑓娑撯偓濞喡ゎ唲缂佸啩绱伴悽鐔稿灇 18 閸斻劋缍旈惃鍕煀 `dqn_latest.pt` 閸?`dqn_best.pt`閵?

8. 瀹告彃鍨归梽銈囨晸閹存劗娈?`reference_peach_circuit.state`閿涘eference 閸掓繂顫愰悩鑸碘偓浣界熅缁惧じ绗夐崘宥勫▏閻劊鈧?

9. 閺堚偓缂佸牆鍠呯€规氨鎴风紒顓濆▏閻劎骞囬張澶屾畱 mGBA prestart state閿?

```text
checkpoints/mgba_start.state
checkpoints/mgba_start.json
```

鐠?state 鐎电懓绨?track 35 閻?Race prestart 閻樿埖鈧緤绱濋弳鍌欑瑝鏉╀胶些閸?Time Trial閿涘奔绡冩稉宥勫▏閻?Reference state閵?

### Checkpoint 閸滃瞼鐢荤拋顓☆嚔娑?

1. 閺冄勀侀崹瀣Ц 8/24 閸斻劋缍旀潏鎾冲毉閿涘本鏌婂Ο鈥崇€烽弰?18 娑擃亜濮╂担婊嗙翻閸戠尨绱濊ぐ鍏碱劃娑撳秷鍏橀惄瀛樺复缂侇叀顔勯妴?
2. 閺?`dqn_latest.pt` 閸?`dqn_best.pt` 瀹歌尙些閸斻劌鍩岄敍?

```text
checkpoints/legacy_8action/
```

3. 閺傛媽顔勭紒鍐х窗娴犲酣娴傞崚婵嗩潗閸?8閸斻劋缍旂純鎴犵捕閿涘苯鑻熼悽鐔稿灇閺傛壆娈?`dqn_latest.pt` 閸?`dqn_best.pt`閵?
4. 缂侇叀顔勬担璺ㄦ暏 `--resume <checkpoint>`閿涙矖--timesteps` 鐞涖劎銇氱槐顖濐吀閹槒顔勭紒鍐╊劄閺佸府绱濇稉宥嗘Ц閺堫剚顐奸弬鏉款杻濮濄儲鏆熼妴?
5. checkpoint 娣囨繂鐡ㄧ純鎴犵捕閵嗕胶娲伴弽鍥╃秹缂佹嚎鈧椒绱崠鏍ф珤閵嗕够teps_done 閸?best reward閿涙被eplayBuffer 娑撳秳绻氱€涙﹫绱濈紒顓☆唲閸氬骸鍘涢悽銊︽煀閺嶉攱婀伴柌宥嗘煀婵夘偄鍘栭妴?

6. 閻㈠彉绨幐浣虹敾閺冨爼妫垮锝勭秴閸愬秵顐兼穱顔芥暭閿涘本妫?24 閸斻劋缍斿Ο鈥崇€锋稊鐔峰嚒缁夎濮╅崚甯窗

```text
checkpoints/legacy_24action_old_durations/
```

瑜版挸澧犳稉宥呭晙娴ｈ法鏁?`0.2 / 0.4 / 0.6` 鏉╂瑧绮嶉弮褎銆傛担宥冣偓?

9. 闂呭繐鎮楅崣鍫濆閸忋儱濮為柅?閸婃帟婧?`1.2` 閸婂秵妞傞梹璺ㄧ級閺€鎾呯礉閸ョ姵顒?`0.2/0.4/0.6` 濡楋絼缍呭Ο鈥崇€锋稊鐔峰嚒缁夎濮╅崚甯窗

```text
checkpoints/legacy_24action_02_04_06/
```

瑜版挸澧犻張澶嬫櫏閸斻劋缍旈弮鍫曟毐閿?

```text
閸忔湹绮崝銊ょ稊閿?.2 / 0.4 / 0.5 缁?
閸旂娀鈧?閸婃帟婧呴敍?.24 / 0.48 / 0.6 缁?
```

10. 閸掔娀娅?coast 閸?brake 閸氬函绱濋崝銊ょ稊缁屾椽妫挎禒?4闂勫秳璐?8閿涙稑鍨归梽銈呭閻?4閸斻劋缍斿Ο鈥崇€峰鎻掔秺濡楋絽鍩岄敍?

```text
checkpoints/legacy_24action_before_removing_coast_brake/
```

11. Epsilon 鐠嬪啫瀹抽崠鍝勫瀻妫ｆ牗顐肩拋顓犵矊閸滃瞼鐢荤拋顓ㄧ窗

```text
妫ｆ牗顐肩拋顓犵矊閿?.0 閳?0.2
缂侇叀顔勯敍?  0.6 閳?0.2
exploration_fraction = 0.8
```

缂侇叀顔勯弮?epsilon 閸涖劍婀℃禒?.6闁插秵鏌婂鈧慨瀣剁礉閹稿婀板▎鈥冲⒖娴ｆ瑦顒為弫鎷屸€滈崙蹇ョ礉閺堚偓娴ｅ簼绻氶幐?.2閵?

12. DQN 缂佸牊顒涚拠顓濈疅娣囶喗顒滈敍?
   - 閻喐顒滅紒鍫燁剾閿涘潚inish/abort閿涘绱癭done=True`閿涘D target 娑?bootstrap閿?
   - 閺冨爼妫块梽鎰煑閹?stuck 鐎佃壈鍤ч惃?truncation閿涙瓱pisode 娴?reset閿涘奔绲?transition 閻?`done=False`閿涘D target 缂佈呯敾娴ｈ法鏁?`next_state` 閻ㄥ嫭濮岄幍锝嗘弓閺夈儱娲栭幎銉ｂ偓?

娓氬顩?checkpoint 鐠佹澘缍嶆稉?`steps_done=1000`閿涘奔绗呮稉鈧潪顔剧敾鐠侇厼鍩?000濮濄儻绱?

```text
remaining = 2000 - 1000 = 1000
epsilon horizon = floor(0.8 鑴?1000) = 800
epsilon start = 0.6
epsilon final = 0.2
```

缂侇叀顔勯崨鎴掓姢娑撳秹娓剁憰渚€顤傛径鏍︾炊 epsilon 閸欏倹鏆熼敍宀勭帛鐠併倕宓嗘稉濠呭牚鐟欏嫬鍨妴?

### Checkpoint 娣囨繂鐡ㄩ幑鐔锋綎娑撳孩浠径?

1. 娑撯偓濞喡ゎ唲缂佸啩鑵戦弬顓烆嚤閼?`dqn_latest.pt` 閹圭喎娼栭敍瀹峵orch.load` 閹躲儻绱?

```text
PytorchStreamReader failed locating file data/7: file not found
```

2. 濡偓閺屻儱褰傞悳?`dqn_best.pt` 娴犲秴褰查崝鐘烘祰閿涘奔绗?steps_done=2331閵?8閸斻劋缍旈妴浣瑰瘮缂侇厽妞傞梻鏉戞嫲 reward metadata 闁棄鍚嬬€瑰箍鈧?
3. 閹圭喎娼栭弬鍥︽瀹歌弓绻氶悾娆忓煂 `checkpoints/corrupt/dqn_latest_corrupt_20261126_221101.pt`閵?
4. 瀹歌弓绮犻張澶嬫櫏 `dqn_best.pt` 閹垹顦查弬鎵畱 `dqn_latest.pt`閿涘苯褰叉禒銉ф埛缂侇叀顔勭紒鍐︹偓?
5. `DQNAgent.save()` 瀹稿弶鏁兼稉鍝勫斧鐎涙劒绻氱€涙﹫绱?
   - 閸忓牆鍟?`.pt.tmp`閿?
   - 閹存劕濮涢崥搴ｆ暏 `os.replace` 閺囨寧宕插锝呯础閺傚洣娆㈤敍?
   - 娴犮儱鎮楃拋顓犵矊娑擃厽鏌囨稉宥勭窗閻╁瓨甯撮惍鏉戞綎閺冄呮畱 latest checkpoint閵?

### 婵傛牕濮抽弶鍐櫢閺堚偓缂佸牊鏂佹径?

閺堫剝鐤嗛崘宥嗩偧閹绘劙鐝柨娆掝嚖鐞涘奔璐熼崪宀€顫幘鐐村劦缂冩熬绱?

```text
backwards       -1.25 閳?-2.5 / 缁?
wrong speed     -0.25 閳?-0.5 鑴?normalized_speed / 缁?
correct speed    娣囨繃瀵?+0.1 鑴?normalized_speed / 缁?
wall            -1.0 閳?-10.0 / collision
```

閸ョ姵顒濊ぐ鎾冲閿?

- 闁挎瑨顕ら弬鐟版倻闁喎瀹抽幆鈺冪稈閺勵垱顒滅涵顔芥煙閸氭垿鈧喎瀹虫總鏍уС閻?閸婂稄绱?
- 绾扮増鎸掗幆鈺冪稈濮ｆ柨鍨垫慨瀣閺堫剟鐝?0閸婂稄绱?
- 闁插秴顦叉潪顒€鎮滈幆鈺冪稈瑜版挸澧犳稉?`-0.2 / repeat step`閿涘苯褰ч柦鍫濐嚠鏉╃偟鐢婚崥灞炬煙閸氭垼娴嗛崥?濠曞倻些閵?

### 娴犵粯鍓伴柅鐔峰绾扮増鎸掗崪灞藉冀閸?

1. 绾扮増鎸掑Λ鈧ù瀣暭娑撳搫褰уΛ鈧ù?`hit` 閻ㄥ嫪绗傞崡鍥ㄩ儴閿?

```text
previous.hit != 1 and current.hit == 1
```

娑撳秴鍟€濡偓閺?`speed` 閹?`boosting`閿涘苯娲滃銈勬崲娴ｆ洟鈧喎瀹抽妴浣锋崲娴?Boost 閻樿埖鈧椒绗呴惃鍕煀绾扮増鎸掗柈鎴掔窗閹?`-10`閵?

2. 鐠侇厾绮岄崪宀冪槑娴?step 閺冦儱绻旈弬鏉款杻閿?

```text
hit
boosting
```

娓氬じ绨弽鍛婄叀绾扮増鎸掓禍瀣╂閺勵垰鎯佺悮顐ｎ劀绾噣鍣伴弽鏋偓?

3. 閸欏秴鎮滈幆鈺冪稈閺堫剝闊╂稉搴ㄢ偓鐔峰閺冪姴鍙ч敍姘涧鐟?`isGoingBackwards=16/24`閿涘苯姘ㄩ幐澶嬫闂傚鐤拋?`-2.5 / 缁夋妶閿涙盯鈧喎瀹抽棃鐐烘祩閺冭泛鍟€閸欑姴濮為柨娆掝嚖閺傜懓鎮滈柅鐔峰閹晝缍掗妴?

4. 閺傛澘顤?reward 閸掑棝鍣洪敍?

```text
start:       +2.0閿涘奔绮?prestart 鏉╂稑鍙?lap=0, cp=0
backtrack:   -1.0 鑴?娑撱垹銇戦惃?checkpoint progress
low_speed:   -0.2 鑴?((300 - abs(speed))/300)铏?/ 缁?
```

鐠х柉绐囨總鏍уС濮ｅ繋閲?episode 閸欘亜褰傞弨鍙ョ濞嗏槄绱遍崐鎺椻偓鈧?checkpoint 閸欘亜婀?progress 鐎圭偤妾稉瀣閺冭埖澧告稉鈧▎鈽呯幢娴ｅ酣鈧喓缍掗崷?speed<300 閺冭埖瀵滈弮鍫曟？缁鳖垵顓搁敍?

```text
speed=0    閳?-0.2 / 缁?
speed=150  閳?-0.05 / 缁?
speed閳?00  閳?0
```

### isGoingBackwards=8 閸ョ偠鐨?

閺嶈宓佺拋鐑樻瀮閸滃本娓堕弬鏉款嚠閻撗嶇礉閺堚偓缂佸牊浠径宥勮礋閿?

```text
0/8     閳?閺傜懓鎮滃锝呯埗
16/24   閳?閺傜懓鎮滈柨娆掝嚖
```

鐎圭偟骞囬弬鐟扮础閺勵垱浠径?`BACKWARDS_THRESHOLD = 15`閵嗗倸娲滃銈忕窗

```text
backwards penalty: -2.5 / 缁?  (16/24 閹存牞绀?signed_speed)
wrong-speed penalty: -0.5 鑴?normalized_speed / 缁?
normal-speed reward: +0.1 鑴?normalized_speed / 缁? (0/8 娑撴棃鈧喎瀹抽棃鐐剁)
```

閸氬本妞傞敍瀹峴tart`閵嗕梗progress`閵嗕梗lap` 閸?`finish` 婵傛牕濮抽柈钘夘杻閸旂姳绨￠弬鐟版倻闂傘劍甯堕敍姘煙閸氭垿鏁婄拠顖涙娑撳秴鍟€閸欐垶鏂佹潻娆庣昂閸撳秷绻樼猾璇差殯閸旀唻绱濋柆鍨帳鏉烇箒绶犻弬婊呪敍鐠х柉绐囩痪鑳箯瀵?`start=+2` 閸氬海鎴风紒顓㈡晩鐠囶垵娴嗛崥鎴欌偓?

### 閸婃帟婧呴柅鐔峰缁楋箑褰挎穱顔筋劀

鐠侇厾绮岄弮銉ョ箶娑擃厼鈧帟婧呴弮璺哄毉閻?`speed=65280/65296`閵嗗倽绻栨禍娑樷偓鍏煎瘻16娴ｅ秵婀佺粭锕€褰块弫瀛樻殶鐟欙綁鍣撮崥搴㈡Ц閿?

```text
65280 閳?-256
65296 閳?-240
```

閻滄澘婀?`config.MEMORY_FIELDS["speed"]` 瀹歌弓绮?`|u2` 閺€閫涜礋 `|i2`閿涘本妫╄箛妞剧窗閻╁瓨甯撮弰鍓с仛鐠愮喖鈧喎瀹抽妴淇絜ward 娴犲秳绻氶悾娆愭￥缁楋箑褰挎潏鎾冲弳閻ㄥ嫬鍚嬬€圭娴嗛幑顫偓鍌濈閻?`signed_speed` 娴兼熬绱?

- 鐟欙箑褰?`backwards` 閹晝缍掗敍?
- 鏉╂稑鍙嗛柨娆掝嚖閺傜懓鎮滈柅鐔峰閹晝缍掗敍?
- 娑撳秴鍟€鐞?`max(0, speed)` 閹搭亝鍨?閼板本绱℃總鏍モ偓?

闂呭繐鎮楅柌宥嗘煀閻㈢喐鍨氭禍?Lua bridge閿涘苯缍嬮崜?schema 娑?`08a888fb86e5`閵嗗倸鎮庨幋鎰颁淮濞村绁寸拠鏇犫€樼拋銈忕窗

```text
00ff -> -256
f0ff -> -16
```

`RewardCalculator` 閸︺劏绀嬮柅鐔峰鏉堟挸鍙嗘稉瀣倱閺冩湹楠囬悽鐔荤閻?`backwards` 閸?`speed` 閸掑棝鍣洪敍娑樻倱娑撯偓闁喎瀹虫径褍鐨幐澶嬵劀鐢憡鏌熼崥鎴ｇ翻閸忋儲妞傞敍瀹峴peed` 閸掑棝鍣烘稉鐑橆劀閵嗗倹澧嶉張?`ReinforceLearning/src` 娑撳娈?Python 閺傚洣娆㈠鏌ュ櫢閺備即鈧俺绻?`py_compile`閵?

### 妫ｆ牕濮╂担婊冩祼鐎规矮璐熼崝鐘烩偓?

閻滎垰顣ㄩ悳鏉挎躬閸︺劍鐦″▎?`reset()` 閸氬海娈戠粭顑跨娑擃亜鍠呯粵鏍у繁閸掕埖澧界悰宀嬬窗

```text
accelerate / 0.6 s
```

鐎电懓绨查崝銊ょ稊缁便垹绱?`2`閵嗗倻骞嗘晶鍐潗缂佸牐绻戦崶鐐茬杽闂勫懏澧界悰宀€娈戦崝銊ょ稊缁便垹绱╅敍宀冾唲缂?replay 娴ｈ法鏁?`info["action_index"]`閿涘矂浼╅崗宥嗗Ω缂冩垹绮剁拠閿嬬湴娴ｅ棙婀幍褑顢戦惃鍕З娴ｆ粌鍟撻崗銉х病妤犲被鈧倽顔勭紒鍐ㄦ嫲鐠囧嫪鍙婇弮銉ョ箶閺傛澘顤冮敍?

```text
forced_action
requested_action_index
```

閸氬牊鍨氶悳顖氼暔濞村鐦涵顔款吇閿涙氨顑囨稉鈧▎陇顕Ч?reverse 閺冭泛鐤勯梽鍛⒔鐞?accelerate/0.6閿涙稓顑囨禍灞绢偧鐠囬攱鐪?reverse 閺冭埖顒滅敮鍛婂⒔鐞?reverse/0.24閵嗗倹澧嶉張澶屾祲閸?Python 閺傚洣娆㈠鏌モ偓姘崇箖 `py_compile`閵?

### 鐠х柉绐囩拠鍓р柤娑撳骸顨涢崝鍙樻叏婢?

閺堫剝鐤嗛弽瑙勫祦鐠侇厾绮岀拠濠冩焽鐎瑰本鍨氶崶娑€嶆穱顔芥暭閿?

1. `isGoingBackwards` 閹垹顦茬拋鐑樻瀮閸欙絽绶為敍姝?/8` 濮濓絽鐖堕敍瀹?6/24` 闁挎瑨顕ら敍娌桞ACKWARDS_THRESHOLD=15`閵?
2. `start`閵嗕梗progress`閵嗕梗lap`閵嗕梗finish` 婵傛牕濮虫晶鐐插閺傜懓鎮滈梻銊﹀付閿涘苯褰ч張澶嬫煙閸氭垶顒滅敮闀愮瑬 `signed_speed>=0` 閺冭泛褰傞弨淇扁偓?
3. 鐠侇厾绮岄弨閫涜礋缁鳖垵顓搁柌宀€鈻肩喊鎴窗缁楊兛绔存潪?1000 濮濄儻绱濇稊瀣倵 2000閵?000閵?000閳ワ腹鈧附鐦″▎鈥愁杻閸?1000 濮濄儻绱辨妯款吇 `total_timesteps=1000`閿涘矂娼?1000 閸婂秵鏆熸导姘ⅵ閸楁媽顒熼崨濞库偓?
4. `lap` 閺堫亜鍨垫慨瀣閺冭泛鎯庨悽銊ㄦ崳鐠烘垵濮╂担?mask閿涘苯褰ф穱婵堟殌 `accelerate/turn_left/turn_right` 閻?9 娑擃亜濮╂担婊愮幢鏉╂稑鍙?`lap=0` 閸氬孩浠径宥呭弿闁?18 娑擃亜濮╂担婧库偓?

閸氬牊鍨氬ù瀣槸瀹告煡鐛欑拠?`flag8` 娑撶儤顒滅敮鎼炩偓涔lag16` 娑撳秷骞忓妤勬崳鐠烘垵顨涢崝渚库偓浣芥崳鐠烘垿妯佸▓?reverse 鐞氼偊妯嗗顫幢閹碘偓閺堝娴夐崗?Python 閺傚洣娆㈤柅姘崇箖 `py_compile`閵?

### 閸旂姵娼堥幒銏㈠偍

娑撴椽浼╅崗?epsilon 闂呭繑婧€闂冭埖顔屾径褔鍣洪柅澶嬪閺冪姵鍓版稊澶屾畱閸欏秴鎮滈崪宀冪箾缂侇厽绱撶粔浼欑礉閺傛澘顤冮崝銊ょ稊缂佸嫭甯扮槐銏℃綀闁插稄绱?

```text
accelerate       50%
turn_left        10%
turn_right       10%
drift_left       10%
drift_right      10%
reverse          10%
```

閸氬奔绔撮崝銊ょ稊缂佸嫮娈戞稉澶夐嚋閹镐胶鐢婚弮鍫曟？閺夊啴鍣搁惄绋挎倱閵嗕炕restart action mask 娴兼艾鍘涙潻鍥ㄦ姢娑撳秴褰查悽銊ュЗ娴ｆ粣绱濋崘宥咁嚠閸撯晙缍戦弶鍐櫢瑜版帊绔撮崠鏍电幢鏉╂稑鍙?`lap=0` 閸氬孩浠径宥呯暚閺佹潙鍨庣敮鍐︹偓鍌濐嚉缁涙牜鏆愰崣顏冪稊閻劋绨拋顓犵矊閹恒垻鍌ㄩ敍瀹焤eedy 鐠囧嫪鍙婃稉宥呭綀瑜板崬鎼烽妴?

閺冨爼妫块幆鈺冪稈瀹歌弓绮?`-0.05 / 缁夋妶 閹绘劙鐝崚?`-0.25 / 缁夋妶閿涘苯宸辨惔锔胯礋閸樼喐娼甸惃?5 閸婂稄绱辨潻娆庣窗闂勫秳缍嗛崢鐔锋勾缁涘绶熼崪灞炬￥閺佸牏宸奸崝銊ょ稊閻ㄥ嫰鏆遍張鐔锋礀閹躲儯鈧?

### 閺堚偓閺?000濮濄儴鐦栭弬?

鐠侇厾绮岄弮銉ョ箶 `train_20261126_232853.jsonl`閿?

- 1000濮濄儻绱漞psilon 娴?.999闂勫秴鍩?.2閿涘苯閽╅崸鍥╁0.52閿?
- 閸斻劋缍旈崚鍡楃娑?accelerate 219閵嗕龚rift_left 207閵嗕龚rift_right 195閵嗕辜urn_left 145閵嗕辜urn_right 135閵嗕购everse 99閿?
- 娑撱倓閲?episode 闁棄婀?time limit 閹搭亝鏌囬敍瀹篹ward 閸掑棗鍩嗙痪?-955.9 閸?-824.6閿涘畭wall` 娑?`backwards` 閺勵垯瀵岀憰浣界妞ゅ箍鈧?

鐠囧嫪鍙婇弮銉ョ箶 `evaluate_20261126_233748.jsonl`閿?

- greedy 鐠囧嫪鍙婃稉顓炲涧閺?accelerate 48 濞喡扳偓涔紆rn_left 3 濞嗏槄绱?
- 缁?濮濄儱鎮楁径姘偧閸戣櫣骞?`isGoingBackwards=16`閿涘苯鍩岀粭?1濮濄儳鐤拋?reward 缁?-195.7閿涘奔绮涢張顏堚偓姘崇箖 prestart閵?

鏉╂瑨顕╅弰搴ょ槑娴间即妯佸▓闈涘嚒缂佸繐鐣崗銊х搏鏉?epsilon閿涘矂妫舵０妯圭瑝閺勵垪鈧粓娈㈤張鐑樺赴缁便垹銇婃径姘ｂ偓婵撶礉閼板本妲歌ぐ鎾冲 Q 缂冩垹绮跺鑼病瑜般垺鍨氭禍鍡涙晩鐠囶垳鐡ラ悾銉ｂ偓鍌氬閺夊啯甯扮槐銏㈡暏娴滃簼绗呮稉鈧潪顔款唲缂佸啯鏁奸崰鍕閺堢儤鐗遍張顒婄礉娑撳秴绨查幎濠傜秼閸撳秴娼?checkpoint 缂佈呯敾瑜版挷缍旈崣顖炴浆鐠ч鍋ｉ妴?

鐠侯垰绶炲Λ鈧弻銉ュ絺閻滃府绱?026-11-27 08:59 閻ㄥ嫬濮為弶鍐╁赴缁便垼顔勭紒鍐х箽鐎涙ê婀?`checkpoints/weighted_exploration/dqn_latest.pt`閿涘奔绲?09:00 閻ㄥ嫯鐦庢导鏉垮鏉炵晫娈戦弰顖涙＋閻?`checkpoints/dqn_latest.pt`閵嗗倷琚卞▎鈩冩瀮娴犲墎娈戦崫鍫濈瑖娑撳秴鎮撻敍灞芥礈濮濄倛顕氱拠鍕強娑撳秵妲搁張鈧弬鎷岊唲缂佸啰娈戦惄瀛樺复缂佹挻鐏夐妴鍌氭倵缂侇叀鐦庢导鏉跨箑妞よ濞囬悽銊唲缂佸啫鎳℃禒銈勮厬閸氬奔绔存稉?`--save-dir` 娑撳娈?checkpoint閵?

### PPO 閻欘剛鐝涢悧鍫熸拱

閺傛澘顤冮悪顒傜彌 PPO 鐎圭偟骞囬敍灞肩瑝娣囶喗鏁?DQN 閻?checkpoint 閺嶇厧绱￠敍?

- `ppo_agent.py`閿涙NN actor-critic閵嗕沟asked Categorical policy閵嗕笩AE閵嗕赋PO clipped objective閵嗕箍alue loss 閸?entropy regularization閿?
- `train_ppo.py`閿?28-step rollout閵嗕礁顦?epoch 閺囧瓨鏌婇妴涓ONL 閺冦儱绻旈崪宀€瀚粩?checkpoint閿?
- `evaluate_ppo.py`閿涙氨鈥樼€规碍鈧呮畱 PPO policy 鐠囧嫪鍙婇敍?
- actor 閸掓繂顫?bias 娴ｈ法鏁?50% accelerate閵?0% turn閵?0% drift閵?0% reverse 閻ㄥ嫬鍘涙宀嬬幢
- checkpoint 姒涙顓绘穱婵嗙摠閸?`ReinforceLearning/checkpoints/ppo/ppo_latest.pt`閿?
- `ppo_test.py` 瀹告彃婀?CPU 娑撳﹤鐣幋鎰濞嗏€冲閸氭垯鈧線鍣伴弽鏋偓涓烝E閵嗕礁寮弫鐗堟纯閺傛澘鎷?checkpoint I/O smoke test閵?

### PPO 妫ｆ牗顐?00濮濄儴鐦栭弬?

`ppo_train_20261127_090514.jsonl` 閻ㄥ嫯鐦栭弬顓熸▔缁€鐚寸窗

- 缁楊兛绔村銉ュ繁閸?`accelerate/0.6s` 閸?`speed=-240`閵嗕梗direction_forward=False`閿涘矁顕╅弰?reset 閹恒儱褰堟禍鍡曠娑擃亝婀幁銏狀槻閹存劙娼ゅ銏ｆ崳閻愬湱娈戦悩鑸碘偓渚婄幢
- 鐠囥儱绱撶敮?episode 閻ㄥ嫬澧犻崡濠冾唽閹镐胶鐢绘禍褏鏁?`backwards` 閸?`wall` 婢堆呯稈閿?
- 闂呭繐鎮?PPO 閻?entropy 韫囶偊鈧喍绮犵痪?.57闂勫秴鍩岀痪?.13閿涘瞼鐡ラ悾銉ヮ攽缂傗晛鍩?`drift_left`閿涘苯鍙￠崙铏瑰箛433濞嗏槄绱?
- 閸ョ姵顒濇潻娆愵偧鐠侇厾绮岄惃鍕箯 drift 娑撳秷鍏橀崣顏囆掗柌濠佽礋缁涙牜鏆愰柅澶嬪閿涘矁鎹ｉ悙鍦Ц閹線鏁婄拠顖欑瘍濮光剝鐓嬫禍鍡氼唲缂佸啯鏆熼幑顔衡偓?

閻滎垰顣ㄥ鎻掝杻閸?prestart 閺嶏繝鐛欓敍姘涧鐟?`abs(speed)>=100` 閹?`time>500`閿涘苯姘ㄩ崚銈呯暰 state 閸旂姾娴囨径杈Е楠炲爼鍣哥拠鏇礉娑撳秴鍟€閹跺﹤鈧帟婧呮稉顓犳畱閻樿埖鈧礁缍嬫担婊冩値濞夋洝鎹ｉ悙骞库偓?

### 闁喎瀹冲锝咁殯閸旈亶妾锋担?

濮濓絽鐖堕弬鐟版倻闁喎瀹虫總鏍уС娴?`+0.1` 闂勫秳璐?`+0.02`閿?閸婂秹妾锋担搴礆閿涙盯鏁婄拠顖涙煙閸氭垿鈧喎瀹抽幆鈺冪稈娴犲秳绻氶幐?`-0.5`閿涘奔绗夐梾蹇旀拱濞喡ょ殶閺佹挳妾锋担搴涒偓鍌涙闂傚瓨鍎电純姘矝娑?`-0.25 / 缁夋妶閵?

### 闁喎瀹虫總鏍уС閸滃矂鏆遍張鐔告￥鏉╂稑鐫嶉幆鈺冪稈閺囧瓨鏌?

闁喎瀹虫總鏍уС閻滄澘婀崣顏勵嚠閿?

```text
isGoingBackwards == 8
娑?signed speed >= 300
```

閸欐垶鏂?`+0.02 鑴?normalized_speed 鑴?seconds`閵嗗倸鍙炬担娆愭煙閸氭垶鍨ㄦ担搴ㄢ偓鐔稿剰閸愬吀濞囬悽?`-2.5 鑴?normalized_speed 鑴?seconds` 閻ㄥ嫬銇囩純姘躲€嶉妴?

閺傛澘顤冩禍瀣╂閸?`no_progress`閿涙艾婀張澶嬫櫏濮ｆ棁绂岄悩鑸碘偓浣风瑓鏉╃偟鐢?0缁夋帗鐥呴張澶嬵劀鐢憡鏌熼崥鎴犳畱閺?checkpoint 鏉╂稑瀹抽弮鑸靛⒏ `-10.0`閿涘矂娈㈤崥搴ㄥ櫢閺傛媽顓搁弮璁圭幢妤傛﹢鈧喓绮崷鍫滅瘍娴兼艾褰堥崚鎷岊嚉閹晝缍掗妴?

绾扮増鎸掗崡铏缂?`wall` 瀹歌弓绮?`-10.0` 闂勫秳璐?`0.0`閿涘苯宓嗛崚鐘绘珟閸楄櫕妞傜喊鐗堟寬 reward 閹晝缍掗敍娑氼潾閹剧偟绮虹拋鈥虫嫲鏉╃偟鐢?濞嗭紕顫幘鐐垫畱 earlyStop 娴犲秳绻氶悾娆嶁偓?

闁棗鎮滅純?`backwards` 瀹歌弓绮?`-2.5 / 缁夋妶 閹绘劙鐝崚?`-25.0 / 缁夋妶閿涘苯宓嗛崢鐔告降閻?0閸婂稄绱盽0/8` 濮濓絽鐖堕弬鐟版倻閻ㄥ嫬鍨界€规矮绗夐崣妯糕偓?

### 閹镐胶鐢婚弮鍫曟？閺€閫涜礋 1/2/3 閹糕€茬秴

缁涙牜鏆愭禒宥囧姧鏉堟挸鍤?8娑擃亞顬囬弫锝呭З娴ｆ粣绱濇担鍡樼槨娑擃亜濮╂担婊呯矋閸氬牏骞囬崷銊ゅ▏閻劋绗佹稉顏呭瘮缂侇厽妞傞梻瀛樺皡娴ｅ稄绱?

```text
accelerate/reverse: 0.5 + 閹糕€茬秴*0.15 = 0.65 / 0.80 / 0.95 缁?
turn_left/turn_right: 0.3 + 閹糕€茬秴*0.10 = 0.40 / 0.50 / 0.60 缁?
drift_left/drift_right: 閺嗗倹瀵滄潪顒€鎮滈崗顒€绱℃径鍕倞 = 0.40 / 0.50 / 0.60 缁?
```

瀵搫鍩楁＃鏍уЗ娴ｆ粍鏁兼稉?`accelerate / 閹糕€茬秴1`閿涘苯鐤勯梽鍛瘮缂侇厽妞傞梻缈犺礋0.65缁夋帇鈧倹妫╄箛妤佹煀婢?`duration_level`閿涘本妫崺杞扮艾0.2/0.4/0.5閻?checkpoint 娑撳秴鍟€娑撳骸缍嬮崜宥嗗瘮缂侇厽妞傞梻纾嬵嚔娑斿鍚嬬€瑰箍鈧?

### PPO 缂侇叀顔勯崚?000濮濄儳娈戦崐鎺曟簠鐠囧﹥鏌?

`ppo_train_20261127_093835.jsonl` 娴?`ppo_clean2/ppo_latest.pt` 閻?000濮濄儳鐢荤拋顓炲煂4000濮濄儯鈧倻鐢荤拋顓燁唽閸斻劋缍旂紒鐔活吀閿?

```text
reverse      963
turn_left    721
turn_right   614
accelerate   269
drift_left   248
drift_right  185
```

`reverse` 閻ㄥ嫬甯慨?reward 楠炲啿娼庣痪?`-2.33`閿?63濞嗏€茶厬閺?93濞嗭繝鈧喎瀹虫稉楦跨閵?15濞嗏剝鏌熼崥鎴︽晩鐠囶垽绱遍崥?episode 閻?`backwards` 閸?`no_progress` 娑旂喖鍏橀弰顖氱发婢堆呮畱鐠愮喖銆嶉妴鍌氭礈濮濄倕鈧帟婧呮稉宥嗘Ц鐞氼偄顨涢崝鍗炲毐閺佹壆娲块幒銉ヮ殯閸旀唻绱濋懓灞炬Ц缁涙牜鏆愰崷銊ユ綎閺傜懓鎮滈崪宀€顫幘鐐叉倵閻ㄥ嫭婀伴崷鐗堜划婢跺秶濮搁幀浣疯厬瑜般垺鍨氭禍鍡楃湰闁劍娓舵导妯糕偓鍌氭倵缂侇叀鈧啳妾婚幎?reverse 闂勬劕鍩楅崷銊ょ秵闁?閸椻€茬秶閹垹顦茬粣妤€褰涢敍宀冣偓灞肩瑝閺勵垱妫ら弶鈥叉閸忎浇顔忛妴?

### Reference reward 濡€崇础

姒涙顓?`REWARD_MODE` 瀹告彃鍨忛幑顫礋 `reference`閿?

- checkpoint 婵傛牕濮抽幐?`floor(8700 / ((lapsize/4)*3))` 閸斻劍鈧浇顓哥粻妤嬬幢
- wall 閸楄櫕妞?reward 瑜版挸澧犳稉?`0`閿涙被eference 閻?hit 閺夆€叉娴犲秶鏁ゆ禍搴ｎ潾閹剧偟绮虹拋鈥虫嫲 earlyStop閿?
- terrain 濮ｅ繗娉曟潻?0娑擃亝鐖堕幋蹇旀闂傛潙宕熸担宥埿曢崣?`-15`閿?
- backwards 濮ｅ繗娉曟潻?0娑擃亝鐖堕幋蹇旀闂傛潙宕熸担宥勭瑬 `isGoingBackwards>15` 鐟欙箑褰?`-2`閿?
- time 閸?`race_state=115` 娑撴棁娉曟潻?0娑擃亝鐖堕幋蹇旀闂傛潙宕熸担宥嗘鐟欙箑褰?`-1`閿涘矂鈧喎瀹?1080閺冩湹璐?`-0.5`閿?
- 鏉╃偟鐢?濞?wall hit 娴兼碍褰侀崜宥囩波閺?episode閵?

閸樼喐娼甸惃鍕殰鐎规矮绠?reward 娴犲秳绻氶悾娆忔躬娴狅絿鐖滄稉顓ㄧ礉娴?reference 濡€崇础娑?speed閵嗕苟o_progress閵嗕购epeat閵嗕勾ow_speed 缁涘顤傛径鏍€嶆稉?閵嗗倸鎮庨幋鎰Ц閹焦绁寸拠鏇炲嚒妤犲矁鐦?checkpoint閵嗕辜imer閵嗕簚all 閸?backwards 娴滃娆㈤妴?

### PPO Reference 1000 濮濄儱顢戠紓鈺佸煂 accelerate

閺堚偓閺?`ppo_train_20261127_112042.jsonl` 閻ㄥ嫯顔勭紒鍐ㄥЗ娴ｆ粈绮涢張澶庢祮閸氭垵鎷?drift閿?

```text
accelerate 387
turn_right 193
drift_left 151
turn_left 133
drift_right 106
reverse 30
```

娴ｅ棛鈥樼€规碍鈧嗙槑娴?`ppo_evaluate_20261127_113808.jsonl` 娑?`accelerate=49/49`閵嗗倽鐦庢导鎷屽缓鏉╁湱顑?濮濄儲瀣侀崚棰佺濞?checkpoint `+280`閿涘奔绠ｉ崥?`lap=0, cp=0` 娑撯偓閻╃繝绗夐幒銊ㄧ箻閿涘本瀵旂紒顓炲綀閸?`terrain=-15` 閸?`wall=-10` 缁涘绨ㄦ禒鍓佺稈閵嗗倽顔勭紒鍐х矝閺堝濮╂担婊勫赴缁鳖澁绱濇担?greedy policy 瀹歌尙绮￠柅澶嬪娴滃棔绔存稉顏佲偓婊冩倻閸撳秴濮為柅鐔剁稻娑撳秵甯规潻娑掆偓婵堟畱鐎瑰鍙忛崝銊ょ稊閵?

鏉╂瑨顕╅弰?Reference reward 閺堫剝闊╁▽鈩冩箒鐠侊紕鐣婚柨娆掝嚖閿涙稐绗呮稉鈧銉ョ安閸忓牏鏁ら崶鍝勭暰鏉烆剙鎮?baseline 閹?curriculum 妤犲矁鐦夐柆鎾圭熅閺傜懓鎮滈敍宀冣偓灞肩瑝閺勵垰褰х紒褏鐢绘晶鐐插鐠侇厾绮屽銉︽殶閵?

### 閺傛澘顤?Teacher Demonstration / Behavior Cloning

閺傛澘顤?`demonstration.py`閿?

- `record` 鐠囪褰囬惇鐔风杽 Windows 闁款喚娲忛悩鑸碘偓浣告嫲 mGBA 閻㈠娼伴敍灞肩瑝濞夈劌鍙嗛崝銊ょ稊閿?
- `train` 閻劌寮绘径缈犳唉閸欏鍠岀拋顓犵矊 PPO actor閿? 缁濮╂担婊呯矋閸?+ 3 缁粯瀵旂紒顓熸闂傝揪绱濋獮鍫曠帛鐠併倓濞囬悽銊┾偓鍡涱暥閻?class weights 闂勫秳缍?accelerate/level1 閸嬪繒鐤嗛敍?
- 閺€顖涘瘮瑜版挸澧?1/2/3 閹镐胶鐢婚弮鍫曟？閹糕€茬秴閿涘苯鑻熼弽瑙勫祦 teacher 鏉╃偟鐢婚幐澶夌秶閸斻劋缍旈惃鍕闂傛挳鈧瀚ㄩ張鈧幒銉ㄧ箮閹糕€茬秴閿?
- 瑜版洖鍩楅幐澶愭暛娑?X閵嗕焦鏌熼崥鎴︽暛閵嗕讣閿涘湙BA R閿涘鈧箲閿涘湙BA B閿涘绱漄 閸嬫粍顒涜ぐ鏇炲煑閿?
- CPU 閸氬牊鍨氶弫鐗堝祦瀹告煡鈧俺绻?behavior-cloning閵嗕恭heckpoint 娣囨繂鐡ㄩ崪?`PPOAgent.load_policy` smoke test閵?

閺冄呮畱 flat-18 BC checkpoint 娑撳孩鏌婇崣灞姐仈 actor 娑撳秴鍚嬬€圭櫢绱濋棁鈧憰浣烘暏閸氬奔绔存稉?`teacher.npz` 闁插秵鏌婄拋顓犵矊 BC閵?

閸欙箑顦婚崣鎴犲箛楠炴湹鎱ㄦ径宥勭啊缁€鐑樻殌 observation 妫板嫬顦╅悶鍡曠瑝娑撯偓閼疯揪绱伴弮?`demonstration.py` 娣囨繂鐡ㄩ崢鐔奉潗閸楁洖鎶氶敍宀冣偓宀€骞嗘晶?`step()` 娴ｈ法鏁?`max_frames(previous, current)`閵嗗倻骞囬崷銊ョ秿閸掓儼鍓奸張顒€鍑￠弨閫涜礋閻╃鎮撻惃?max-frame observation閿涙稐鎱ㄦ径宥呭閻㈢喐鍨氶惃?`teacher.npz` 闂団偓鐟曚線鍣搁弬鏉跨秿閸掕绱濋崥锕€鍨?BC 鐠侇厾绮屾潏鎾冲弳娑撳酣妫撮悳顖濈槑娴兼媽绶崗銉ュ瀻鐢啩绗夐崥灞烩偓?

### BC 闂傤厾骞嗛幘鐐差暰鐠囧﹥鏌?

娴ｈ法鏁ゆ穱顔碱槻閸氬海娈?`teacher_maxframe.npz` 闁插秵鏌婄拋顓犵矊瀵版鍩?`bc_initial_split_v2.pt`閵嗗倹娓堕弬鎷岀槑娴奸鑵戦崝銊ょ稊閸掑棗绔锋稉鐚寸窗

```text
accelerate 22
turn_left  11
turn_right  8
```

閸欏疇娴嗛獮鏈电瑝閺勵垶娈㈤張鐑樼Х婢惰鲸鍨ㄩ崙顓犫敄娴溠呮晸閿涙稒鏆€鐢牊鏆熼幑顔昏厬娴犲秵婀?6娑撶尯ight閺嶉攱婀伴妴鍌炴６妫版ɑ妲?BC 閸︺劎顬囩痪璺ㄣ仛閺佹瑥鎶氭稉濠傚櫙绾喚宸煎鍫ョ彯閿涘奔绲鹃梻顓犲箚閺冩湹绱伴崶鐘辫礋娑撯偓濞喡や氦瀵邦喖浜稿顔跨箻閸忋儲鏆€鐢牊鐥呴張澶庮洬閻╂牜娈戠憴鍡氼潕閻樿埖鈧緤绱濋梾蹇撴倵鏉╃偟鐢荤拠顖氬灲楠炶埖鎸掓晶娆嶁偓鍌濈箹閺?behavior cloning 閻?covariate shift/compounding error閿涘奔绗夐弰顖氬礋缁绢垰濮╂担婊冨瀻缁銇旈柨娆掝嚖閵?

閸氬海鐢婚棁鈧憰?DAgger 閹存牗瀵?PPO 閸愬磭鐡ユ潏鍦櫕瑜版洖鍩楃痪鐘绘晩閺佺増宓侀敍娑氭埛缂侇厼褰ч悽銊ь瀲缁?teacher.npz 鐠侇厾绮岄敍宀勬４閻滎垵銆冮悳棰佺瑝娴兼俺鍤滈崝銊﹀复鏉╂垶鏆€鐢牄鈧?

### DAgger 閼存碍婀版稉搴⒛侀崹瀣閻?

閺傛澘顤?`dagger.py`閿涙tudent 娴?PPO/BC checkpoint 妞归箖鈹掗敍瀹糴acher 閹稿鏁幒銉ь吀娑撳绔存稉顏勫枀缁涙牭绱濋獮鎯邦唶瑜?`teacher_mask`閵嗕繖demonstration.py train` 娴兼俺绻冨?DAgger 閺傚洣娆㈡稉顓犳畱 student 閼奉亙瀵岄弽閿嬫拱閿涘苯褰ф担璺ㄦ暏 teacher 缁剧姵顒滈弽閿嬫拱閵?

瀹告彃鍨归梽?`ReinforceLearning/checkpoints` 娑撳澧嶉張?`.pt/.pth` 閺冄勀侀崹瀣瀮娴犺绱盽mgba_start.state/json`閵嗕焦妫╄箛妤€鎷?`teacher_*.npz` 缁€鐑樻殌閺佺増宓佹穱婵堟殌閵嗗倸缍嬮崜宥夋付鐟曚礁鍘涢悽銊︽殌鐢牊鏆熼幑顕€鍣稿?`bc_dagger_init.pt`閿涘苯鍟€鏉╂稖顢?DAgger 闁插洭娉﹂妴?

DAgger 瀹告彃顤冮崝鐘叉倵閸欎即鏁惄妯兼磧閹貉嶇窗teacher 閸?student 閸斻劋缍旈幐浣虹敾閺堢喖妫块幐澶夌瑓閻ㄥ嫮绫傞柨娆撴暛娑旂喍绱版穱婵堟殌娑撹桨绗呮稉鈧崘宕囩摜閻?pending correction閿涘奔绗夋导姘礈鏉烆喛顕楅弮璺虹碍閼板奔娑径渚库偓鍌濇崳鐠烘垵澧犵悮?action mask 缁備焦顒涢惃?reverse/drift 娴犲秳绗夋导姘复缁犅扳偓?

閸氬本妞傜粔濠氭珟娴?`automatic.press_buttons()` 娑擃厽鐦℃稉顏勫З娴ｆ粓鍣告径宥嗗⒔鐞?`_focus_mgba()` 閻ㄥ嫯顢戞稉鎭掆偓鍌滃箛閸︺劎骞嗘晶鍐ㄥ涧閸?reset 閺冩儼浠涢悞锔跨濞?mGBA閿涘矂浼╅崗?student 閹镐胶鐢婚幎銏犲窗閸撳秴褰寸粣妤€褰涢崪宀勭炊閺嶅洨鍔嶉悙骞库偓?

瑜版洖鍩?teacher demonstration閿?

```powershell
python demonstration.py record --output E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\demonstrations\teacher.npz
```

閹稿鏁弰鐘茬殸閿?

```text
X                         accelerate
X + Left/Right            turn_left/turn_right
X + S + Left/Right        drift_left/drift_right
Down + Z                  reverse
Q                         stop recording
```

鐠侇厾绮?behavior-cloning student閿?

```powershell
python demonstration.py train --data E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\demonstrations\teacher.npz --output E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\ppo_bc\bc_initial.pt --epochs 20 --device cuda
```

娴?student baseline 閸掓繂顫愰崠?PPO閿?

```powershell
python train_ppo.py --bc-init E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\ppo_bc\bc_initial.pt --timesteps 1000 --learning-rate 0.00005 --entropy-coef 0.01 --clip-ratio 0.1 --save-dir E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\ppo_bc_rl --device cuda
```

`--bc-init` 閸欘亜濮炴潪?teacher 閻?actor 缂冩垹绮堕敍灞肩瑝缂佈勫閺?optimizer閿涙稑娲滃銈堢箹閻╃缍嬫禍搴℃躬 behavior-cloning baseline 娑撳﹨绻樼悰宀冧氦瀵?PPO 瀵邦喛鐨熼妴鍌濐嚉濞翠胶鈻兼稉宥勭窗閼奉亜濮╅崣鎴︹偓浣规殌鐢牆濮╂担婊愮幢瑜版洖鍩楅弮璺哄涧鐠囪褰?mGBA 缁愭褰涙稉顓犳畱閻喎鐤勯柨顔炬磸鏉堟挸鍙嗛崪灞界秼閸撳秶鏁鹃棃顫偓?

### 閺傝顢?A閿涙艾娴愮€规艾鎶氶崥搴ｎ伂

閺傛澘顤?`fixed_mgba_env.py`閿涘奔濞囬悽?mGBA Lua 閻?`setKeys + runFrame` 閺囧じ鍞?SendInput + sleep閿涙矖train_ppo.py` 閸?`evaluate_ppo.py` 姒涙顓绘担璺ㄦ暏 `--backend fixedmgba`閿涘本妫?mGBA 娴犲秴褰查悽?`--backend mgba` 鐎靛湱鍙庨妴?

`state_reader.lua` 閻?Lua bridge 瀹告彃顤冮崝?`STEP <request> <keymask> <frames>` 閸涙垝鎶ら敍灞借嫙闁插秵鏌婇悽鐔稿灇閼存碍婀伴敍娌梖ixed_mgba_test.py` 閻劋绨宀冪槈閸ュ搫鐣剧敮褍濮為柅鐔粹偓渚€浠村ù瀣嫲 observation閵?

閸欙箑顦绘穱婵堟殌 `retro_env.py` 閸?`retro_test.py` 娴ｆ粈璐?Stable-Retro 閸欘垶鈧鎮楃粩顖ょ幢閸?`Reference/MarioKartSuperCircuit-GbAdvance` 娑擃叀藟姒绘劒绨?`metadata.json`閵嗕梗rom.sha`閵嗕梗rom.gba` 閸滃本鐗撮惄顔肩秿 state閿涘苯鑻熺亸?scenario 閹稿洤鎮滅€圭偤妾€涙ê婀惃?`script_race.lua`閵嗕總table-Retro Windows 濠ф劗鐖滈弸鍕紦瀹告彃浠犲顫礉瑜版挸澧犳稉宥勭稊娑撴椽绮拋銈堢熅瀵板嫨鈧?

#### 閺傝顢?A 閻喎鐤勯懕鏃囩殶鐠佹澘缍嶉敍?026-11-27閿?

- 瑜版挸澧?mGBA 娑?`0.10.5`閿涘矂鐝禍搴濇叏婢跺秹妯嗘繅鐐茬础 `runFrame()` 闂傤噣顣介惃?`0.10.2`閵?
- 閺堚偓閸掓繀绮?`frame` 閸ョ偠鐨熼崘鍛村劥瀵邦亞骞嗙拫鍐暏 `runFrame()` 娴兼岸妯嗘繅鐑囩礉閺傝顢嶅鍙夋暭娑撹櫣婀＄€圭偠绶崗銉ユ姎閸楀繗顔呴妴?
- 閼辨棁鐨熼弮璺哄絺閻滄澘鑻熸穱顔碱槻閸楀繗顔呴崣鍌涙殶妞ゅ搫绨柨娆掝嚖閿涙瓍ython 閸欐垿鈧?`STEP <keymask> <frames> <request_id>`閿涘ua 閻滄澘婀幐澶婃倱娑撯偓妞ゅ搫绨憴锝嗙€介妴?
- 瑜版挸澧?Lua 閸?`keysRead` 閸ョ偠鐨熸稉顓☆啎缂冾喗瀵滈柨顕嗙礉鏉堟挸鍙嗛幎鏇⑩偓鎺嶇瑝娓氭繆绂嗘Η鐘崇垼閵嗕線鏁惄妯绘暈閸忋儲鍨ㄧ粣妤€褰涢懕姘卞妽閵?
- `python fixed_mgba_test.py --steps 5 --action 0` 瀹告煡鈧俺绻冮敍? 濞?`accelerate` 閸斻劋缍旈崸鍥劀鐢摜绮ㄩ弶鐕傜礉闁喎瀹?`170 閳?526 閳?776 閳?806`閿涘瞼顑?4 濮濄儴娉曠痪鍨嫙瀵版鍩?checkpoint 婵傛牕濮?`+320`閵?
- `python train_ppo.py --backend fixedmgba --bc-init .../bc_dagger_v1.pt --timesteps 64 --rollout-steps 64 --checkpoint-interval 64 --save-dir .../ppo_fixedmgba_smoke --device cuda` 瀹告煡鈧俺绻冮敍姘暚閹?64 娑擃亜娴愮€规艾鎶氶崝銊ょ稊閵嗕椒绔村▎?PPO 閺囧瓨鏌婇獮鏈电箽鐎?checkpoint閿涙稖绻嶇悰宀勨偓鐔哄芳缁?`0.85閳?.39 loop/s`閵?
- `python evaluate_ppo.py --backend fixedmgba --checkpoint .../ppo_fixedmgba_smoke/ppo_latest.pt --episodes 1 --max-steps 10 --device cuda` 瀹告煡鈧俺绻冮敍?0 濮濄儴鐦庢导鏉跨暚閹存劧绱濋崝銊ょ稊缂佺喕顓告稉?`accelerate=8, reverse=2`閿涘瞼鐤拋?reward `190`閿涘本妫╄箛妤€鍑￠崘娆忓弳 `ReinforceLearning/log/ppo_evaluate_20261127_145801.jsonl`閵?
- 閺傝顢?A 閻ㄥ嫬娴愮€规艾鎶?smoke test閵嗕赋PO 閺囧瓨鏌婇崪?PPO 鐠囧嫪鍙婇崸鍥у嚒鐎圭偤妾柅姘崇箖閵嗕總table-Retro 娴犲秵婀€瑰顥婇敍灞肩瑝娴ｆ粈璐熸妯款吇閸氬海顏妴?

#### 绾扮増鎸掓總鏍уС閺堚偓缂佸牆鐨獮鍛划婢跺稄绱?026-11-27閿?

- `REFERENCE_REWARD["wall"]` 閸滃苯鍚嬬€瑰綊鍘ょ純?`REWARD_WEIGHTS["wall"]` 閺堚偓缂佸牏鈥樼€规矮璐?`-0.5`閵?
- 瑜版挸澧犲В蹇庨嚋閺傛壆娈戠喊鐗堟寬娑撳﹤宕屽▽鎸庡⒏ `-0.5`閿涙矖hit` 娴犲秶鏁ゆ禍搴ｎ潾閹剧偟绮虹拋掳鈧焦妫╄箛妤€鎷版潻鐐电敾 7 濞嗭紕顫幘鐐叉倵閻?earlyStop閵?
- 閹镐胶鐢婚幒銉ㄐ曟稉宥勭窗闁劕鎶氱憴锕€褰傛禍瀣╂閿涘矂鍣搁弬鐗堟緱瀵偓閸氬骸鍟€濞嗏€冲絺閻?`闂?閳?` 閹靛秷顔囪ぐ鏇氳礋閺傛壆顫幘鐐偓?

#### PPO 鏉烆剙鎮滈幒銏㈠偍娑撳骸濮╂担婊冨坊閸欒绱?026-11-27閿?

- 鐏忓棛绮嶉崥鍫濆З娴ｆ粌鍘涙宀冪殶閺佺繝璐?`accelerate=0.50, turn_left=0.20, turn_right=0.10, drift_left=0.10, drift_right=0.05, reverse=0.05`閿涘本鐦℃稉顏嗙矋閸氬牏娈戞稉澶夐嚋閹镐胶鐢婚弮鍫曟？濡楋絼缍呯粵澶嬵洤閻滃洢鈧?
- actor 閺傛澘顤?18 缂佺繝绗傛稉鈧崝銊ょ稊 one-hot 鏉堟挸鍙嗛敍姝欳NN(image) -> cat(features, previous_action) -> shared MLP`閵?
- PPO rollout buffer閵嗕礁寮弫鐗堟纯閺傝埇鈧胶鈥樼€规碍鈧嗙槑娴兼澘鎷?DAgger 閸у洣绻氱€?娴肩娀鈧帒濮╂担婊冨坊閸欏眰鈧?
- 婢х偛濮炵涵顒佲偓褍涔忛崣鍏呯鞍閺傘儲甯洪惍渚婄窗瀹革箒娴嗛幋鏍т箯濠曞倻些閸氬海娈戞稉瀣╃閸愬磭鐡ユ稉宥堝厴閸欏疇娴嗛幋鏍у礁濠曞倻些閿涙稑褰告笟褍鎮撻悶鍡愨偓鍌欑稊閻劍妲稿☉鍫ユ珟瀹革箑褰搁崝銊ょ稊娑撯偓濮濄儰绔撮幑銏㈡畱闂囧洩宕遍妴?
- 閺傛澘顤?checkpoint v2閿涙稒妫?image-only checkpoint 娴兼碍濡搁弬鏉款杻閸樺棗褰舵潏鎾冲弳閺夊啴鍣哥悰銉╂祩閸氬骸濮炴潪濮愨偓鍌涙＋ checkpoint 閸楀洨楠囬崪?BC 閸掓繂顫愰崠鏍ㄦ actor 娴兼碍瀵滈弬鏉垮帥妤犲矂鍣搁弬鏉垮灥婵瀵查敍灞肩閸氬氦顔勭紒鍐ㄥ讲缂佈呯敾鐎涳缚绡勯悩鑸碘偓浣烘祲閸忚櫕顩ч悳鍥モ偓?
- 妤犲矁鐦夐柅姘崇箖閿涙瓪ppo_test.py`閵嗕礁鐤勯梽?64 濮濄儲妫?checkpoint 閸楀洨楠囬妴? epoch BC fixed-frame 鏉堟挸鍙?smoke test閵嗕礁鍙忛柈銊ф祲閸忚櫕鏋冩禒?`py_compile`閵?

#### 鏉╃偟鐢婚崥灞炬煙閸氭垼顢戞稉鐑樺劦缂冩熬绱?026-11-27閿?

- 娣囶喖顦叉禍?Reference 濡€崇础濮濄倕澧犲▽鈩冩箒閹恒儱鍙?`repeat_action` 閻ㄥ嫰妫舵０妯糕偓?
- `turn_left`/`drift_left` 鏉╃偟鐢婚柅澶嬪閿涘本鍨?`turn_right`/`drift_right` 鏉╃偟鐢婚柅澶嬪閺冭绱濆В蹇庨嚋閸氬海鐢婚崘宕囩摜閹?`-100.0`閵?
- 閸旂娀鈧喐鍨ㄩ崐鎺曟簠娴兼岸鍣哥純顔跨箾缂侇厽鏌熼崥鎴礉閸ョ姵顒濆锝呯埗閻╁鍤庣悰宀勨敀娑撳秴褰堢純姘剧幢瀹革箑褰搁弬鐟版倻娑斿妫块惃鍕€栭幀褌绨伴弬銉﹀负閻胶鎴风紒顓犳晸閺佸牄鈧?
- fixed-mGBA閵嗕焦妫?mGBA 閸?Retro 娑撳閲滈悳顖氼暔閸у洤鍑￠幒銉ュ弳 `repeat_action`閿涘本妫╄箛妞捐厬閻?`components.repeat_action` 閸欘垳娲块幒銉︾壋閺屻儯鈧?

#### 閸ュ搫鐣炬潪顒€鎮滈幐浣虹敾閺冨爼妫块敍?026-11-27閿?

- 閺堝鏅ラ崝銊ょ稊閻?18 娑擃亞缂夐崙蹇庤礋 10 娑擃亷绱癮ccelerate/reverse 閸氬嫪绻氶悾?3 娑擃亝瀵旂紒顓熸闂傝揪绱濋崶娑氼潚 turn/drift 閸欘亙绻氶悾娆忔祼鐎?`0.5 s`閵?
- 閺堝鏅ョ槐銏犵穿娑?`0,1,2,4,7,9,10,11,13,16`閿涙稑鍙炬稉?`4/7/13/16` 閸掑棗鍩嗙€电懓绨插锕佹祮閵嗕礁褰告潪顑锯偓浣镐箯濠曞倻些閵嗕礁褰稿鍌溞╅惃鍕祼鐎?0.5 缁夋帇鈧?
- fixed-mGBA閵嗕焦妫?mGBA閵嗕阜etro閵嗕赋PO 鐠侇厾绮?鐠囧嫪鍙婇崪?DQN 閹恒垻鍌ㄩ弶鍐櫢閸忋劑鍎存担璺ㄦ暏鐠囥儲婀侀弫鍫熷负閻降鈧?
- 閸斻劋缍旈崗鍫ョ崣閸︺劍甯洪惍浣告倵娴犲秵寮х搾?`accelerate=0.5, turn_left=0.2, turn_right=0.1, drift_left=0.1, drift_right=0.05, reverse=0.05`閵?
- `ppo_test.py` 閸滃苯濮╂担婊喰掗惍?smoke test 瀹告煡鈧俺绻冮妴?

#### 閸欏秴鎮滈幆鈺冪稈閹绘劙鐝敍?026-11-27閿?

- Reference 閸欏秴鎮滄禍瀣╂閻?`-2.0` 閹绘劙鐝稉?`-10.0`閵?
- 鐟欙箑褰傞弶鈥叉娣囶喗顒滄稉琛♀偓娓€isGoingBackwards > 15` 閹?signed speed < 0閳ユ繐绱濇稉鏃€鐖堕幋蹇撳敶 `time` 鐠恒劏绉?10 閸楁洑缍呴妴?
- 娣囶喖顦叉禍鍡涘劥閸掑棗鈧帟婧呭銉╊€?`isGoingBackwards` 娴犲秳璐?0/8閵嗕椒绲剧€圭偤妾柅鐔峰娑?`-240/-256` 閺冭埖鐥呴張澶婂冀閸氭垶鍎电純姘辨畱濠曞繑绀婇妴?

#### 缁備胶鏁ゅ鍌溞╅崝銊ょ稊閿?026-11-27閿?

- 閺堝鏅ラ崝銊ょ稊缁屾椽妫挎禒?10 娑擃亣绻樻稉鈧銉х級閸戝繋璐?8 娑擃亷绱濋崣顏冪箽閻?accelerate閵嗕辜urn_left閵嗕辜urn_right閵嗕购everse閵?
- 閺堝鏅ョ槐銏犵穿娑?`0,1,2,4,7,9,10,11`閿涙矖turn_left` 閸?`turn_right` 閸ュ搫鐣?`0.5 s`閿涘畮ccelerate/reverse 娣囨繃瀵旀稉澶嬨€傞幐浣虹敾閺冨爼妫块妴?
- fixed-mGBA閵嗕焦妫?mGBA閵嗕阜etro閵嗕赋PO 鐠侇厾绮?鐠囧嫪鍙婃稉?DQN 閹恒垻鍌ㄩ崚鍡楃閸у洨顩﹀?drift閵?
- checkpoint 閸楀洨楠囨稉?v4閿涙稑濮炴潪?v3 閸欏﹥娲块弮?checkpoint 閺冩湹绱版穱婵堟殌鐟欏棜顫庢稉璇插叡閸?critic閿涘奔绲?actor 閹稿妫?drift 閻?8 閸斻劋缍旈崗鍫ョ崣闁插秵鏌婇崚婵嗩潗閸栨牓鈧?

#### 閸氬本鏌熼崥鎴炲劦缂冩艾顔旈梽鎰剁礄2026-11-27閿?

- 娣囨繄鏆€ `repeat_action=-100`閿涘奔绲炬禒搴樷偓婊咁儑娴滃本顐肩粩瀣祮婢跺嫮缍掗垾婵婄殶閺佺繝璐熼垾婊嗙箾缂侇厼鎮撻弬鐟版倻缁?3 濞嗏€崇磻婵顦╃純姘ｂ偓婵勨偓?
- 閸氬本鏌熼崥鎴狀儑 1閵? 濞嗏€虫綆娑撳秶缍掗敍娑氼儑 3 濞嗏€冲挤娴犮儱鎮楀В蹇庨嚋閸愬磭鐡ラ幍?`-100`閵?
- 閸旂娀鈧喐鍨ㄩ崐鎺曟簠娴兼碍濡告潻鐐电敾鐠佲剝鏆熷〒鍛存祩閿涙稑鍨忛幑銏犲煂閸欏秵鏌熼崥鎴炴娴犲孩鏌婇弬鐟版倻閻ㄥ嫮顑?1 濞嗭繝鍣搁弬鎷岊吀閺佽埇鈧?

#### 缁備胶鏁ら崐鎺曟簠閸斻劋缍旈敍?026-11-27閿?

- 閺堝鏅ラ崝銊ょ稊缁屾椽妫挎禒?8 娑擃亞缂夐崙蹇庤礋 5 娑擃亷绱濋崣顏冪箽閻?accelerate閵嗕辜urn_left閵嗕辜urn_right閵?
- 閺堝鏅ョ槐銏犵穿娑?`0,1,2,4,7`閿涙稑涔忛崣瀹犳祮閸ュ搫鐣?`0.5 s`閿涘苯濮為柅鐔剁箽閻?`0.65/0.8/0.95 s`閵?
- reverse 閸?drift 閸у洩顫?action mask 濮橀晲绠欑粋浣诡剾閿涙矞heckpoint 閸楀洨楠囨稉?v5閿涘本妫?checkpoint 妫ｆ牗顐肩紒顓☆唲閺?actor 閹稿鏌婇惃?5 閸斻劋缍旈崗鍫ョ崣闁插秵鏌婇崚婵嗩潗閸栨牓鈧?

#### 娑撳濮╂担婊冩祼鐎规碍妞傞梹澶哥瑢濮掑倻宸兼稉濠囨閿?026-11-27閿?

- 閺堝鏅ラ崝銊ょ稊娴?5 娑擃亞缂夐崙蹇庤礋 3 娑擃亷绱癮ccelerate 閸ュ搫鐣?`0.8 s`閿涘urn_left/turn_right 閸ュ搫鐣?`0.5 s`閵?
- 閺堝鏅ョ槐銏犵穿娑?`1,4,7`閿涙矖reverse`閵嗕梗drift_left`閵嗕梗drift_right` 閸忋劑鍎寸粋浣烘暏閵?
- 娑撳閲滈崝銊ょ稊閻ㄥ嫬鍨垫慨瀣洤閻滃洦娓剁紒鍫ｇ殶閺佺繝璐?`accelerate=0.60, turn_left=0.25, turn_right=0.15`閿涘本鈧鎷版稉?1閵?
- 濮ｅ繋閲滈崥鍫熺《閸斻劋缍旈惃鍕付缂佸牏鐡ラ悾銉︻洤閻滃洨鈥栭幀褔妾洪崚璺烘躬 `[0.20, 0.60]`閿涙稐绗傛稉瀣閸?softmax 閹衡晝鐖滈崥搴㈠⒔鐞涘矉绱濋獮璺烘倱閺冨墎鏁ゆ禍搴ㄥ櫚閺嶅嘲鎷?PPO 閺囧瓨鏌婇妴?
- checkpoint 閸楀洨楠囨稉?v7閿涙稑濮炴潪鑺ユ纯閺?checkpoint 閺冩湹绻氶悾娆掝潒鐟欏瀵岄獮鎻掓嫲 critic閿涘奔绲?actor 閹稿绗侀崝銊ょ稊閸忓牓鐛欓柌宥嗘煀閸掓繂顫愰崠鏍モ偓?

#### 鏉烆剙鎮滈崥搴″繁閸掕泛濮為柅鐕傜礄2026-11-27閿?

- 娑撻缚袙閸愭娊鐝０?checkpoint 婵傛牕濮崇€佃壈鍤ч垾婊嗘祮瀵垰鎮楃紒褏鐢绘潪顒€闆嗛垾婵堟畱閸斻劋缍旈懛顏嗘祲閸忕绱濋弬鏉款杻鏉烆剙鎮滄稉濠囨閵?
- 娴犵粯鍓版稉鈧▎陇娴嗛崥鎴濇倵閻ㄥ嫪绗呮稉鈧銉╁厴閸欘亣鍏橀弰?accelerate閿涙稒澧界悰灞藉闁喎鎮楅幍宥夊櫢閺傛澘绱戦弨鍙ョ安娑擃亜濮╂担婧库偓?
- 鐠囥儴顫夐崚娆戞纯閹恒儰缍旈悽銊ょ艾 action mask閿涘奔绗夋笟婵婄 `repeat_action` 閺佹澘鈧厧銇囩亸蹇ョ礉楠炶泛鎮撻弮鍓佹暏娴滃氦顔勭紒鍐︹偓浣界槑娴兼澘鎷?DAgger閵?
- 鐠囥儳鈥栫憴鍕灟娴兼岸妯嗗銏ｇ箾缂侇叀娴嗛崥鎴礉閸ョ姵顒濋幀銉ラ泦閹存牗甯€婢舵潙绻€妞ゅ鈧俺绻冮垾婊嗘祮閸?閳?閸旂娀鈧?閳?鏉烆剙鎮滈垾婵嬧偓鎰劄鐎瑰本鍨氶妴?

#### 鐠х柉绐囬崥搴ｇ彌閸楀啿绱戦弨鎯у弿闁劌濮╂担婊愮礄2026-11-27閿?

- 娣囶喖顦叉禍?`lap=2005` 閹镐胶鐢荤€涙ê婀弮璁圭礉濮掑倻宸奸弮銉ョ箶闂€鎸庢埂閸欘亝妯夌粈?3 娑擃亜濮╂担婊呮畱闂傤噣顣介妴?
- 濮ｅ繗鐤?reset 閸氬海顑囨稉鈧銉ょ矝瀵搫鍩楁稉鏂垮涧閸忎浇顔?`accelerate`閵?
- 缁楊兛绔村銉﹀⒔鐞涘苯鎮楃粩瀣祮瀵偓閺€鎯у弿闁?5 娑擃亜濮╂担婊愮礉`prestart` 闁儲绁存稉宥呭晙闂€鎸庢埂鐏炲繗鏂€閸婃帟婧呴崣宥嗗ⅵ閸斻劋缍旈妴?

#### 閸у繗鎹ｅ銉ょ瑢閹镐胶鐢婚崣宥呮倻閺冣晛浠犻敍?026-11-27閿?

- 瀵搫鍩楃挧鐤獓閸斻劋缍旈崥搴礉婵″倹鐏?signed speed 娴ｅ簼绨?100 閹存牗鏌熼崥鎴炴弓閸氭垵澧犻敍宀€鐝涢崡铏焻閺?episode閿涘eason=`launch_failed`閵?
- 娴犵粯鍓版潻鐐电敾 20 娑擃亜鍠呯粵?`direction_forward=False` 閺冨墎鐝涢崡铏焻閺傤叏绱漴eason=`too_many_backwards_decisions`閵?
- 閺冣晛浠犻崥搴㈩劀鐢?reset閿涘矂浼╅崗宥勭濞嗏€虫綎鐠ч攱顒為幋鏍у幢婢ф瑤楠囬悽鐔告殶閻у彞閲滈惄绋挎倱閻?`-25` 閺嶉攱婀伴妴?

#### Checkpoint 鐠囧墽鈻肩拋顓犵矊閿?026-11-27閿?

- PPO 鐠侇厾绮岄崪宀冪槑娴肩増鏌婃晶?`--target-cp`閿涘矂绮拋銈囶儑娑撯偓闂冭埖顔岄惄顔界垼娑?`progress>=4`閿涘牏顑囨稉鈧稉顏勭杽闂?checkpoint `cp=4`閿涘鈧?
- 閸掓媽鎻惄顔界垼閺?episode 閹存劕濮涚紒鍫燁剾閿涘eason=`target_cp_reached`閿涘苯鑻熸０婵嗩樆閼惧嘲绶?`+20` 閻╊喗鐖ｆ總鏍уС閵?
- 鐠侇厾绮屾稉顓炵暚閹存劗娲伴弽鍥ф倵閼奉亜濮╅崜宥堢箻閸掗绗呮稉鈧稉?checkpoint閿涘潉4 閳?8 閳?12閳ヮ泦閿涘绱濇稉宥夋付鐟曚線鍣搁崥顖樷偓?
- 閺呭楠囬弶鈥叉閺€閫涜礋閸氬奔绔撮惄顔界垼鏉╃偟鐢婚幋鎰 3 濞嗏槄绱濋柆鍨帳娑撯偓濞嗏€茶寧楠炴悂鈧俺绻冪亸杈箖閺冣晜褰佹姗€姣︽惔锔衡偓?
- 娴犺缍嶆径杈Е闁垝绱板〒鍛存祩鏉╃偟鐢婚幋鎰濞嗏剝鏆熼妴?
- 濮ｅ繑顐奸崚鎷屾彧閻╊喗鐖ｉ柈鎴掔窗閸樼喎鐡欑憰鍡欐磰 `ppo_latest.pt`閿涙稓娲伴弽鍥ㄦ缁狙勫灗閸ョ偤鈧偓閺冭泛鎮撻弽宄板涧閺囧瓨鏌婄拠銉︽瀮娴犺翰鈧?
- 娣囶喖顦?PPO rollout 鏉堝湱鏅敍姝礶rminated 閸?truncated 閸у洨绮撳?GAE 閻ㄥ嫯娉?episode 闁帗甯归敍灞姐亼鐠?episode 閻ㄥ嫭鐗遍張顑跨矝濮濓絽鐖堕崣鍌欑瑢閸欏倹鏆熼弴瀛樻煀閵?
- 閺傛澘顤冮懛顏堚偓鍌氱安閻╊喗鐖ｉ崶鐐衡偓鈧敍姘洤閺?episode 鏉╃偘绗傛稉鈧?checkpoint 闁姤鐥呮潏鎯у煂閿涘瞼鐝涢崡鍐叉礀闁偓娑撯偓缁狙嶇幢婵″倹鐏夋潻鐐电敾 3 濞嗏€炽亼鐠愩儻绱濇稊鐔锋礀闁偓娑撯偓缁狙佲偓?
- 閸ョ偤鈧偓閸欘亝鏁奸崣妯款嚦缁嬪娲伴弽鍥ф嫲娣囨繂鐡ㄧ粵鏍殣閿涘奔绗夐幁銏狀槻閺冄勬綀闁插稄绱濇稊鐔剁瑝闂勫秳缍嗛崚鏉垮灥婵?`cp=4` 娴犮儰绗呴妴?
- 閸氬骸褰撮懘姘拱閺傛澘顤?`-TargetCp` 閸欏倹鏆熼敍宀勭帛鐠併倓绮犵粭顑跨娑擃亪妫?`4` 瀵偓婵鈧?
- 閹存劕濮涢弽鍥у櫙閺€閫涜礋绾喖鐣鹃幀褑鐦庢导浼粹偓姘崇箖瑜版挸澧?checkpoint閿涘矁鈧奔绗夐弰顖濐唲缂佸啴娈㈤張娲櫚閺嶅嘲浼撶亸鏃囩箖瀵垬鈧?

#### 缁绢垵娴嗛崥鎴濆З娴ｆ粈绗岀紒鐔剁閺冨爼鏆遍敍?026-11-27閿?

- 娑撳閲滈張澶嬫櫏閸斻劋缍旂紒鐔剁娑?`0.8 s`閵?
- turn_left/turn_right 閺€閫涜礋閸欘亝瀵滈弬鐟版倻闁款噯绱濇稉宥呭晙閸氬本妞傞幐?A閿涙矘ccelerate 娴犲秳璐?A-only閵?
- 鐠囥儲鏁奸崝銊ф暏娴滃氦袙閸愬啿宕辨晶娆愭閳ユ粏娴嗛崥鎴濇倱閺冭泛濮為柅鐔测偓婵囧瘮缂侇厽濡告潪锕佺窢閹恒劌鎮滈梾婊咁暡閻ㄥ嫰妫舵０姗堢礉楠炴湹璐熺痪顖濇祮閸氭垶褰佹笟娑滃殰閻掕泛鍣洪柅鐔镐划婢跺秶鐛ラ崣锝冣偓?
- checkpoint 閸楀洨楠囨稉?v8閿涘本妫?checkpoint 妫ｆ牗顐肩紒顓☆唲閺?actor 閹稿绗侀崝銊ょ稊閸忓牓鐛欓柌宥嗘煀閸掓繂顫愰崠鏍モ偓?

#### 閸婃帟婧呴崣宥嗗ⅵ鏉烆剙鎮滈敍?026-11-27閿?

- 鐎圭偞绁寸痪?`Left/Right` 閸︺劋缍嗛柅鐔锋嫲閸椻€愁暰閺冩湹绗夌搾鍏呬簰閺€鐟板綁閺傜懓鎮滈敍灞芥礈濮濄倖娴涢幑銏犱箯閸欏疇娴嗛惃鍕瘻闁款喛顕㈡稊澶堚偓?
- `turn_left = Down+B+Right`閿涘畭turn_right = Down+B+Left`閿涘苯鍩勯悽銊モ偓鎺曟簠閺冨墎娴夐崣宥囨畱鏉烆剙鎮滈崗宕囬兇鐎瑰本鍨氶幒澶娿仈閵?
- 閸斻劋缍旂紒鏉戝娴犲秳璐?3閿涘矂浼╅崗宥嗩洤閻滃洣绗呴梽?`20% 鑴?5 = 100%` 鐎佃壈鍤ч幍鈧張澶婂З娴ｆ粏顫﹀鍝勫煑娑撳搫娼庨崠鈧崚鍡楃閵?
- checkpoint 閸楀洨楠囨稉?v9閿涘本妫?checkpoint 妫ｆ牗顐肩紒顓☆唲閺?actor 閹稿绗侀崝銊ょ稊閸忓牓鐛欓柌宥嗘煀閸掓繂顫愰崠鏍モ偓?

#### 閸撳秷绻橀柅鐔峰婵傛牕濮虫稉?0.4 缁夋帒鈧帟婧呴崣宥嗗ⅵ閿?026-11-27閿?

- Reference 闁喎瀹虫い瑙勬暭娑撹櫣鍑藉锝呮倻婵傛牕濮抽敍姘劀鐢憡鏌熼崥鎴滅瑬 signed speed閳?00 閺冭绱濋幐?`1.0 鑴?normalized_speed 鑴?seconds` 鏉╃偟鐢绘總鏍уС閵?
- 閸欏秴鎮滄稉宥呭晙娑撳酣鈧喎瀹虫い褰掑櫢婢跺秶缍掗敍灞肩矝閻㈣京瀚粩瀣畱 `backwards=-10` 娴滃娆㈡径鍕倞閵?
- accelerate 娣囨繃瀵?`0.8 s`閿涘urn_left/turn_right 閻ㄥ嫬鈧帟婧呴崣宥嗗ⅵ缂傗晝鐓稉?`0.4 s`閵?
- checkpoint 閸楀洨楠囨稉?v10閿涙稒妫?checkpoint 妫ｆ牗顐肩紒顓☆唲閺?actor 閹稿绗侀崝銊ょ稊閸忓牓鐛欓柌宥嗘煀閸掓繂顫愰崠鏍モ偓?

#### 閸撳秷绻樻潪顒€鎮滄稉搴♀偓鎺曟簠閸欏秵澧﹂幏鍡楀瀻閿?026-11-27閿?

- 鐏忓棗澧犳潻娑滄祮閸氭垳绗岄崐鎺曟簠閸欏秵澧﹂幏鍡樺灇娑撳秴鎮撻崝銊ょ稊閿涘矂浼╅崗宥嗗Ω閻╃寮介幐澶愭暛鐠囶厺绠熷ǎ閿嬪灇娑撯偓娑擃亞鐡ラ悾銉ュЗ娴ｆ嚎鈧?
- 閺堝鏅ラ崝銊ょ稊 5 娑擃亷绱癮ccelerate閵嗕辜urn_left閵嗕辜urn_right閵嗕购everse_left_turn閵嗕购everse_right_turn閵?
- accelerate 娑?`A, 0.8 s`閿涙硟urn_left/turn_right 娑?`A+Left`/`A+Right, 0.4 s`閿涙硜everse_left_turn/reverse_right_turn 娑?`Down+B+Right`/`Down+B+Left, 0.4 s`閵?
- 閸掓繂顫愬鍌滃芳娑?accelerate `0.40`閿涘苯鍙炬担娆忔磽娑擃亜濮╂担婊冩倗 `0.15`閿涙稑鎮庡▔鏇炲З娴ｆ粍顩ч悳鍥у隘闂傜繝璐?`[0.10, 0.60]`閵?
- checkpoint 閸楀洨楠囨稉?v11閿涙稑濮炴潪?v1閳ユ悧10 checkpoint 閺冩湹绱版穱婵堟殌鐟欏棜顫庢稉璇插叡閸?critic閿涘奔绲?actor 閹稿绨查崝銊ょ稊閸忓牓鐛欓柌宥嗘煀閸掓繂顫愰崠鏍モ偓?

#### 濡€崇€锋潏鎾冲毉娑撳孩甯扮槐銏☆洤閻滃洦璐╅崥鍫礄2026-11-27閿?

- 娣囶喖顦叉禍鍡欌€栧鍌滃芳閹舵洖濂栫€佃壈鍤ч幍鈧張澶屽Ц閹線鍏樻潏鎾冲毉閸ュ搫鐣?`0.60/0.10...` 濮掑倻宸奸惃鍕潽鎼达箓銈遍崪宀勬６妫版ǜ鈧?
- 鐠侇厾绮岀悰灞艰礋閸掑棗绔烽弨閫涜礋 `50% 鑴?model_probability + 50% 鑴?uniform_probability`閵?
- 娴滄柧閲滈崝銊ょ稊閸忋劑鍎撮崣顖滄暏閺冭埖顩ч悳鍥殰閻掓湹缍呮禍?`[0.10, 0.60]`閿涘苯鎮撻弮鏈电箽閻ｆ瑧缍夌紒婊嗙翻閸戠儤顫惔锔衡偓?
- 闁插洦鐗遍崪?PPO 閺囧瓨鏌婃担璺ㄦ暏閸氬奔绔存稉顏呰穿閸氬牐顢戞稉鍝勫瀻鐢喛绱辩涵顔肩暰閹嗙槑娴奸濞囬悽銊嚉閸掑棗绔烽惃?argmax閵?
- checkpoint 閸楀洨楠囨稉?v13閿涘本妫?checkpoint 妫ｆ牗顐肩紒顓☆唲閺?actor 閹稿缍嬮崜宥呭帥妤犲矂鍣搁弬鏉垮灥婵瀵查妴?

#### 娣囶喖顦查崝銊ょ稊閸忓牓鐛欓崚婵嗩潗閸栨牭绱?026-11-27閿?

- 娣囶喖顦?reset 閸撳秳澶嶉弮鍨涒偓婊€绮庢＃鏍уЗ娴ｆ粌濮為柅鐔测偓婵囧负閻浇顫﹂柨娆掝嚖閻劋绨崚婵嗩潗閸栨牕濮╂担婊冨帥妤犲瞼娈戦梻顕€顣介妴?
- 500 濮濄儱鐤勬宀€娈?checkpoint 閸忓牓鐛欑€圭偤妾稉?`accelerate=1.0`閿涘奔绗夐懗鐣屾暏娴滃氦鐦庢禒閿嬵劀鐢晲绨查崝銊ょ稊鐠侇厾绮岄妴?
- 閺傛澘顤冮悪顒傜彌閻?`racing_action_indices()`閿涘苯濮╂担婊冨帥妤犲苯顫愮紒鍫ｎ洬閻╂牕鍙忛柈?5 娑擃亜鎯庨悽銊ュЗ娴ｆ嚎鈧?
- checkpoint 閸楀洨楠囨稉?v14閿涙稑鎮楃紒顓☆唲缂佸啩绮犲锝団€橀崗鍫ョ崣瀵偓婵鈧?

#### 鏉烆剙鎮滈弮鍫曟？鐠嬪啯鏆ｆ稉?0.6 缁夋帪绱?026-11-27閿?

- 閸ユ稓顫掓潪顒€鎮滈崝銊ょ稊缂佺喍绔存禒?`0.4 s` 瀵ゅ爼鏆遍崚?`0.6 s`閿涘畮ccelerate 娣囨繃瀵?`0.8 s`閵?
- 鏉╃偟鐢绘稉銈嗩偧鏉烆剙鎮滄稉濠囨娴犲秳绻氶悾娆欑礉閸ョ姵顒濇稉鈧▎鈩冧划婢跺秶鐛ラ崣锝嗏偓鏄忔祮閸氭垶妞傞梻缈犺礋 `1.2 s`閵?
- checkpoint 閸楀洨楠囨稉?v12閿涙稒妫?checkpoint 妫ｆ牗顐肩紒顓☆唲閺?actor 閹稿绨查崝銊ょ稊閸忓牓鐛欓柌宥嗘煀閸掓繂顫愰崠鏍モ偓?

#### 閹垹顦查崜宥堢箻闁喎瀹虫總鏍уС閿?026-11-27閿?

- 娣囶喖顦?Reference 濡€崇础濠曞繑甯?`speed` 閸掑棝鍣洪惃鍕６妫版ǜ鈧?
- 瑜版挸澧犻崣顏呮箒 `isGoingBackwards=8` 娑?signed speed閳?00 閺冩湹楠囬悽鐔割劀闁喎瀹虫總鏍уС閿涙稑鍙炬禒鏍Ц閹胶鎴风紒顓濆▏閻劑鈧喎瀹崇純姘躲€嶉妴?
- 闁喎瀹抽崚鍡涘櫤閹稿鐦℃稉鈧銉ヮ嚠鎼存梻娈戝Ο鈩冨珯閺冨爼妫挎潻鐐电敾鐠侊紕鐣婚敍灞肩瑝閸愬秴褰х拋锛勭暬 checkpoint閵嗕礁婀磋ぐ銏犳嫲閸欏秴鎮滄禍瀣╂閵?

#### 閸欏秴鎮滈幆鈺冪稈閸愬秵顐奸幓鎰扮彯閿?026-11-27閿?

- Reference 閸欏秴鎮滄禍瀣╂閻?`-10.0` 閹绘劙鐝稉?`-20.0`閵?
- 鐟欙箑褰傞弶鈥叉娣囨繃瀵旀稉鍝勭杽闂勫懏鏌熼崥鎴︽晩鐠囶垱鍨?signed speed 娑撻缚绀嬮敍灞借嫙娑撴梹鐖堕幋蹇撳敶 `time` 鐠恒劏绉?10 閸楁洑缍呴妴?

#### 閸婃帟婧呴崣宥嗗ⅵ鐠炰礁鍘ょ拹鐔尖偓鐔峰缂冩熬绱?026-11-27閿?

- `reverse_left_turn` 閸?`reverse_right_turn` 閹笛嗩攽閺堢喖妫挎稉宥埿曢崣?`backwards=-20`閵?
- 閸樼喎娲滈弰顖濈箹娑撱倓閲滈幁銏狀槻閸斻劋缍旇箛鍛淬€忛惌顓熸畯娴溠呮晸鐠愮喖鈧喎瀹抽幍宥堝厴鐎瑰本鍨氶幒澶娿仈閵?
- 闂堢偞纭堕崣宥呮倻閻樿埖鈧椒绮涙导姘槱缂冩熬绱辩€圭偤妾崝銊ょ稊娑撳秴鐫樻禍搴♀偓鎺曟簠閸欏秵澧﹂弮璁圭礉鐠愮喖鈧喎瀹抽悡褍鐖剁憴锕€褰傞崣宥呮倻缂冩哎鈧?
- 绾扮増鎸掗妴浣告勾瑜邦潿鈧線鍣告径宥嗘煙閸氭垵鎷伴崜宥堢箻闁喎瀹虫總鏍уС闁槒绶稉宥呭綁閵?

#### 绾扮増鎸掗幆鈺冪稈闁倸瀹抽幓鎰扮彯閿?026-11-27閿?

- 绾扮増鎸掗崡铏閹晝缍掓禒?`-0.5` 閹绘劙鐝崚?`-2.0`閵?
- 娴犲秶鍔ч崣顏勬躬 `hit` 閻ㄥ嫰娼?閳?娑撳﹤宕屽▽鑳曢崣鎴滅濞嗏槄绱濋幐浣虹敾閹恒儴袝娑撳秳绱伴柅鎰姎闁插秴顦查幍锝呭瀻閵?

#### DQN v2閿?026-11-28閿?

- QNetwork 鏉堟挸鍙嗛弬鏉款杻 18 缂佺繝绗傛稉鈧崝銊ょ稊 one-hot閿涘畱heckpoint 閸楀洨楠囨稉?`DQN_CHECKPOINT_VERSION=2`閵?
- DQNAgent 娣囨繂鐡?`previous_action` 閸滃矁绻涚紒顓℃祮閸氭垼顓搁弫甯礉楠炲墎鏁撻幋鎰瑢 PPO 閻╃鎮撻惃鍕箯閸欏厖绨伴弬銉ｂ偓浣芥祮閸氭垵鎮楅崝鐘烩偓鐔峰枎閸楀瓨甯洪惍浣碘偓?
- ReplayBuffer 閺傛澘顤冭ぐ鎾冲/娑撳绔撮崝銊ょ稊閸樺棗褰堕妴浣风瑓娑撯偓閻樿埖鈧礁鎮庡▔鏇炲З娴ｆ粍甯洪惍渚婄礉娴犮儱寮?terminated+truncated 鏉堝湱鏅妴?
- DQN 閺囧瓨鏌婇弨閫涜礋 Double DQN閿涙nline network 闁瀚ㄦ稉瀣╃閸斻劋缍旈敍瀹糰rget network 鐠侊紕鐣荤拠銉ュЗ娴ｆ粎娈戦惄顔界垼 Q閵?
- 娑撳绔撮悩鑸碘偓?argmax 娑撱儲鐗搁崣?`next_action_mask` 闂勬劕鍩楅妴?
- 鐠囧墽鈻奸惄顔界垼閺€顖涘瘮 cp4 鐠у嘲顫愰妴浣界箾缂侇厽鍨氶崝?3 濞喡ゅ殰閸斻劍妾电痪褋鈧浇绻涚紒顓炪亼鐠愩儲鍨ㄩ弰搴㈡▔閸ョ偤鈧偓閺冨墎娲伴弽鍥缁狙佲偓?
- 濮ｅ繑顐奸幋鎰閵嗕焦妾电痪褍鎷伴崶鐐衡偓鈧柈鍊燁洬閻╂牕鎮撴稉鈧稉?`dqn_latest.pt`閵?
- 閺傛澘顤?`dqn_test.py`閿涘矂鐛欑拠浣稿枎閸楀瓨甯洪惍浣碘偓涓積playBuffer閵嗕浇顔勭紒鍐︹偓涔eckpoint 娣囨繂鐡ㄩ崪灞炬＋缂冩垹绮堕崢鍡楀蕉鏉堟挸鍙嗛幍鈺冩樊閿涙保PU smoke test 瀹告煡鈧俺绻冮妴?

#### 閸愭瑥鍙嗛弶鍐妤犲矁鐦夐敍?026-11-28閿?

- 閺堫剚顐兼禒鍛版嫹閸旂姾顕氱亸蹇氬Ν閿涘瞼鏁ゆ禍搴ｂ€樼拋?`note/` 閻╊喖缍嶉崘娆忓弳閺夊啴妾洪崣顖滄暏閿涘奔绗夋穱顔芥暭娴犺缍嶉弮銏℃箒閸愬懎顔愰妴?
- 閸愭瑥鍙嗛幋鎰閸氬函绱濆鈧慨瀣瘻 `note/RL_Algorithm_Review.md` 娣囶喖顦?PPO 閻╃鍙ф禒锝囩垳閵?

#### 閹?`RL_Algorithm_Review.md` 閻ㄥ嫪鎱ㄦ径宥忕窗缂佹挻鐏夌拋鏉跨秿閿?026-11-28閿?

**閻樿埖鈧緤绱版禒锝囩垳瀹稿弶鏁奸敍灞肩稻閸忋劑鍎撮張顏嗙病鏉╂劘顢戞宀冪槈閵?* 閺堫剝鐤嗛崷銊ュ晸鐎瑰奔鍞惍浣告倵濞屸剝婀侀幍褑顢戞禒璁崇秿濞村鐦敍灞肩瘍濞屸剝婀?`git init`閵嗗倷浜掓稉瀣敶鐎圭懓绻€妞ょ粯瀵滈垾婊冪窡妤犲矁鐦夐垾婵堟倞鐟欙綇绱濇稉宥堝厴瑜版挷缍斿韫叏婵傚鈧?

**閺堫亝澧界悰宀€娈戞宀冪槈**

1. `git init` 娑撳骸鐔€缁炬寧褰佹禍銈忕窗閺堫亝澧界悰灞烩偓?
2. `python rl_review_test.py`閿涙碍婀幍褑顢戦妴?
3. `python ppo_test.py`閵嗕梗python dqn_test.py`閿涙碍婀幍褑顢戦妴?
4. 娴犺绔撮弬鍥︽閻?`py_compile`閿涙碍婀幍褑顢戦妴?

**瀹告彃鍟撻崗銉ф畱閺€鐟板З**

1. 鐠恒劌婀€鏉╂稑瀹抽敍鍫熸瀮濡?2.1閿?
   - `observation.py` 閺傛澘顤?`RaceProgressTracker` 閸?`progress_report()`閿涙矖race_progress()` 娣囨繄鏆€娴ｅ棗婀?docstring 閺嶅洦鏁炴稉宥呭讲閻劋绨拋鈥冲瀻閵?
   - 閸﹀牊鏆熼崣妯哄閺冨墎鐤?`_stale_cp`閿涘瞼娲块崚鎷岊嚢閸掔増妲戦弰鐐纯鐏忓繒娈?cp 閹靛秷袙闂勩倧绱濈憰鍡欐磰 `(0,28)閳?1,28)閳?1,0)` 閸滃矁鐑︾敮褌琚辩粔宥嗗剰瑜邦潿鈧?
   - `fixed_mgba_env.py`閵嗕梗enviroment.py`閵嗕梗retro_env.py` 閻ㄥ嫯顕崇粙瀣灲鐎规氨绮烘稉鈧弨纭咁嚢 `reward.progress_tracker.progress`閵?

2. 婵傛牕濮抽敍鍫熸瀮濡?2.2閿?
   - `reward.py` 閻?`_baseline()` 娑撳秴鍟€閹?prestart 鐠囩粯鏆熼敍鍫濐洤 `lap=2005`閿涘缍嬫担婊勬箒閺佸牐绻樻惔锔肩礉閺€閫涜礋 `saw_prestart=True`閵?
   - 妫ｆ牗顐兼潻娑樺弳 `lap=0, cp=0` 闁俺绻?`_consume_start_reward()` 閸欘亜褰傛稉鈧▎?start 婵傛牕濮抽敍娑楄⒈娑擃亜鍨庨弨顖炲厴鐠?lap=0 妫ｆ牗顒炴潻鏂挎礀 0 婵傛牕濮抽妴?
   - `reference` 閸掑棙鏁€瑰矁绂岄悽?`return 0.0` 閺€閫涜礋閸欐垶鏂?`REFERENCE_REWARD["lap"]=800` 娑?`["finish"]=12000`閵?
   - 闂傘劌顨涢崝杈ㄦ暭閹?`best_progress` 閸掋倕鐣鹃梼鏌ュ櫢婢跺秴绶遍崚鍡礉閸﹀牆顨涢崝杈ㄦ暭閹?tracker 绾喛顓婚惃?lap閵?

3. PPO rollout 闁挎瑤缍呴敍鍫熸瀮濡?3.1閿?
   - `act()` 閸愬磭鐡ラ崜宥呮彥閻撗冨坊閸欐彃鐡ㄩ崗?`_pending_history`閿涘畭store()` 娴ｈ法鏁ょ拠銉ユ彥閻撗嗏偓宀勬姜 `_last_history`閵?
   - `behavior_logits` / `evaluate_actions` 閺傛澘顤?`mix` 閸欏倹鏆熼敍娌梩rain_ppo.py` 濮ｅ繋閲?rollout 瀵偓婢跺鏁?`config.exploration_mix(steps)` 閸愯崵绮ㄦ稉鈧▎掳鈧?
   - `compute_gae` 閺傛澘顤冮悪顒傜彌閻?`episode_ends`閿涙瓪dones` 閸欘亝甯堕崚?TD 閻╊喗鐖ｉ敍瀹峞nds` 閹貉冨煑闁帒缍婇幋顏呮焽閵?
   - 鐠?GAE 濞夊嫭绱￠梻顕€顣介弬鍥ㄣ€傞張顏勫灙閸戠尨绱濋弰顖涙拱濞嗭繝顤傛径鏍у絺閻滆埇鈧?

4. 閹恒垻鍌ㄥВ鏂剧伐閿涘牊鏋冨?3.2閿?
   - `POLICY_EXPLORATION_MIX` 0.50 閳?0.02閿涘本鏌婃晶?0.10 閳?0.02 閻?10000 濮濄儵鈧偓閻忣偁鈧?
   - 绾喖鐣鹃幀褑鐦庢导鐗堟暭鐠?`model_logits`閿涘奔绗夐崘宥堫嚢濞ｅ嘲鎮庨崥搴ｆ畱閸掑棗绔烽妴?

5. BC 閸掓繂顫愰崠鏍电礄閺傚洦銆?3.3閿?
   - 閺傛澘顤?`policy_reset_required(args, checkpoint)`閿涘畭--bc-init` 閺冩儼绻戦崶?False閿涘奔绗夐崘宥嗙闂嗚泛濮╂担婊冦仈閵?
   - `demonstration.py` 瑜版洖鍩楅弮璺哄晸閸?`action_names`閿涙稖顔勭紒鍐╂娑撱垹绱旂搾濠勬櫕缁便垹绱╅獮鍓佺埠鐠佲€冲讲閺勭姴鐨犻崝銊ょ稊閵?

6. DQN 閸忋儱褰涢敍鍫熸瀮濡?4.1 / 4.2閿?
   - `train.py` 娑撱倕顦╅崪?`evaluate.py` 娑撯偓婢跺嫭鏁兼稉?`agent.online.action_history_size`閵?
   - `train.py` 瀵洖鍙?`bootstrap`閿涙氨婀＄€圭偟绮撳銏″灗婢舵牠鍎撮柌宥囩枂缂?done閿涘本妞傞梽?閸椻€茬秶閹搭亝鏌囩紒褏鐢?bootstrap閵?
   - 閺傛澘顤?`ReplayBuffer.clear()`閿涘矁顕崇粙瀣缁狙冩嫲閸ョ偤鈧偓閺冭埖绔荤粚鍝勬礀閺€淇扁偓?

7. 閸斻劋缍旈幒鈺冪垳閿涘牊鏋冨锝嗘弓閸掓鍤惃鍕偓锕€鎮庨梻顕€顣介敍?
   - `MAX_CONSECUTIVE_STEERING` 1 閳?3閿涘畭repeat_action` -100.0 閳?-0.5閵?
   - 閸樼喓濮搁幀浣规Ц濮濆鏀ｉ敍姘负閻?1 濞嗏€虫倵鐏忎焦顒存潪顒€鎮滈敍灞筋嚤閼?streak>2 閻ㄥ嫮缍掗崚鍡樻娑撳秷袝閸欐埊绱辨稉鈧弮锔芥杹鐎硅姤甯洪惍渚婄礉-100 缁斿鍩㈤崢瀣箖閸楁洘顐兼潻鍥， +400閵嗗倷琚辨径鍕箑妞よ鎮撻弮鑸垫暭閵?

8. 閸忋劎鈻肩拠鍕強閿涘牊鏋冨?2.2 鐟曚焦鐪伴敍?
   - `evaluate.py`閵嗕梗evaluate_ppo.py` 閺傛澘顤?`--full-race`閿涘苯鍙ч梻顓☆嚦缁嬪妫崑婧库偓?
   - episode 閺冦儱绻旈弬鏉款杻 `max_lap`閵嗕梗max_progress`閵嗕梗finished`閵嗕梗game_time`閵?

9. 鐢嗙珶閻ｅ矉绱欓弬鍥ㄣ€?2.3閿?
   - `fixed_mgba_env.py` 鐠佹澘缍?`frame_start`閵嗕梗frame_end`閵嗕梗frames_executed`閿涙稖顕崇粙瀣殯閸斿崬宕熼悪顒冾唶娑?`curriculum_reward`閵?

10. 閺傛澘顤?`rl_review_test.py`
    - 10 娑擃亞顬囩痪鎸庣ゴ鐠囨洩绱濇稉宥呮儙閸斻劍膩閹风喎娅掗敍姘崇箻鎼达箒銆冮妴浣界儲鐢佲偓涔竢estart/閸婃帟婧呴妴浣风瑏娴犺姤鏆€鐢牐寤烘潻鐟版礀閺€淇扁偓涓烝E 鏉堝湱鏅妴渚€鈧偓閻忣偅娲哥痪瑁も偓涓砅O 閸愯崵绮ㄧ純鎴犵捕濮掑倻宸煎В鏂烩偓涓廞N 閸忋儱褰涢妴浣稿帥妤犲矂鍣哥純顔衡偓浣割殯閸斿崬鐔€缁惧じ绗岀€瑰矁绂岄妴?

**瀹歌尙鐓℃搴ㄦ珦閿涘牊婀宀冪槈閿?*

1. `train_ppo.py` 娑擃參鈧柨鍤悳鎷岀箖 `agent.exploration_mix,,` 閸欏矂鈧褰块敍灞藉嚒娣囶喗顒滄稉鍝勫礋闁褰块敍灞肩稻鐠囥儲鏋冩禒鏈电矤閺堫亞绱拠鎴礉閺勵垱娓堕崣顖濆厴閻ㄥ嫮顑囨稉鈧稉顏呭Г闁挎瑧鍋ｉ妴?
2. `ppo_test.py`閵嗕梗dqn_test.py` 閻ㄥ嫭鏌囩懛鈧鍙夊瘻閺傜増甯洪惍浣筋嚔娑斿鏁奸崘娆欑礄閸忎浇顔忔潻鐐电敾 3 濞嗏€虫倱閸氭垼娴嗛崥鎴礆閿涘本婀潻鎰攽閿涘苯褰查懗鎴掔瑢 `racing_action_indices()` 鐎圭偤妾崣顏勬儙閻?5 娑擃亜濮╂担婊呯矋閸氬牆鍟跨粣浣碘偓?
3. `RaceProgressTracker` 鐎靛厜鈧笓ap 閸欐ê鐨垾婵撶礄閸婃帟婧呯捄銊у殠閿涘瀵滈柌宥囩枂娴滃孩鏌婇崷鍫ｆ崳閻愮懓鐤勯悳甯礉閺佹瑥绗€鏉炪劏鎶楅張顏勭箑鐟曞棛娲婄拠銉︾壉閺堫剨绱濈仦鐐村腹閺傤參鈧槒绶妴?
4. `enviroment.py` 閻?reset 鐠侯垰绶為弰顖氭儊娑旂喖鍣稿?`RewardCalculator`閿涘牅绮犻懓宀勫櫢瀵?tracker閿涘婀柅鎰攽閺嶇顕妴?

**娑撳绔村?*

```powershell
cd ReinforceLearning\src
python -m py_compile config.py observation.py reward.py ppo_agent.py train_ppo.py train.py evaluate.py evaluate_ppo.py fixed_mgba_env.py enviroment.py retro_env.py demonstration.py agent.py rl_review_test.py
python rl_review_test.py
python ppo_test.py
python dqn_test.py
```

閸忓牐绻?`py_compile`閿涘苯鍟€鐠?`rl_review_test.py`閿涘瞼鍔ч崥搴に?`git init` 娑撳骸鐔€缁炬寧褰佹禍銈冣偓鍌滎儑 3閵? 閺夛繝顥撻梽鈺呮付鐟曚胶婀＄€?mGBA 閼辨棁鐨熼幍宥堝厴绾喛顓婚妴?

#### 缁楊兛绔撮幍鐧哥礄缁?1閵? 妞ょ櫢绱氶敍姘辩矒閻愮懓鎶氱拋鈥冲瀻娑?PPO 鐠囧墽鈻奸幁銏狀槻閿?026-11-28閿?

**閹笛嗩攽閼宠棄濮忕拠瀛樻閿涙碍婀伴悳顖氼暔濞屸剝婀?shell/閹笛嗩攽瀹搞儱鍙块敍灞炬￥濞夋洝绻嶇悰?Python閵?* 閸ョ姵顒濋張顒佸濞嗏€冲涧娴溿倓绮禒锝囩垳娑撳孩绁寸拠鏇礉**濞屸剝婀佹禒璁崇秿鏉╂劘顢戠紒鎾寸亯**閵嗗倹澧嶉張澶岀波鐠佸搫娼庢稉娲鐠囪鍞惍浣告倵閻ㄥ嫪姹夊銉﹀腹濠曟棑绱濇稉宥嗘Ц鐎圭偞绁撮妴?

**缁?1 妞ょ櫢绱扮紒鍫㈠仯鐢呮畱鏉╂稑瀹虫稉搴ㄥ櫢婢跺秴婀€婵傛牕濮?*

`reward.py` 娑撱倓閲滄總鏍уС閸掑棙鏁惃鍕暚鐠ф稑娼￠柈钘変粵娴滃棔绗佹径鍕叏閺€鐧哥窗

1. 鐎瑰矁绂岀敮褏骞囬崷銊ㄧ殶閻?`self.progress_tracker.update(state)` 楠炶埖濡哥紒鎾寸亯閸愭瑥鍙?`info["progress"]`閵嗗倸甯弶銉ョ暚鐠ф稑娼￠惄瀛樺复鏉╂柨娲栭敍宀冪箻鎼达箑浠犻崷銊ょ瑐娑撯偓闁捇妫敍?6閿涘绱濋悳鏉跨安娑?87閵?
2. reference 閸掑棙鏁惃鍕箑婵傛牕濮抽悽杈ㄦ￥閺夆€叉 `800` 閺€閫涜礋 `800 鑴?max(0, TOTAL_LAPS - best_lap)`閿涘苯鑻熺純?`best_lap = TOTAL_LAPS`閵嗗倸鍑￠崷銊︾槷鐠ф稐鑵戠拠鏄忕箖 lap=3 閻ㄥ嫭鍎忛崘鍏哥瑓 `remaining=0`閿涘奔绗夐崘宥夊櫢婢跺秴褰?800閵?
3. `self.ended` 閻ㄥ嫭妫柅鈧崚鍡樻暜娑旂喎鍟撻崗?`info["progress"]`閿涘苯娲滃銈夊櫢婢跺秷顕伴崣鏍矒閻愮懓鎶氭潻鏂挎礀 0 婵傛牕濮虫担鍡氱箻鎼达缚绮涢崣顖濐唶瑜版洏鈧?

custom 閸掑棙鏁惃鍕箑婵傛牕濮抽崢鐔告拱鐏忚鲸瀵?`lap_reward(lap, best_lap)` 閸欘亜褰傞張顏囶吀婵傛牜娈戦崷鍫礉閺堫剚顐奸崣顏囁夋禍鍡氱箻鎼达附娲块弬鑸偓?

娴滃搫浼愰幒銊︾川閻ㄥ嫪琚辩粔宥呮姎鎼村繒绮ㄩ弸婊愮窗

- 鐢冪碍 A閿涙瓪(2,28) 閳?鐎瑰矁绂?3,28)`閵嗗倸鐣挧娑樻姎 tracker 閸?lap 2閳?閿涘矁绻樻惔?87閿涘畭remaining=1`閿涘瞼顑囨稉澶婃箑 800閿涘苯鐣挧?12000閵?
- 鐢冪碍 B閿涙瓪(2,28) 閳?濮ｆ棁绂屾稉?3,28) 閳?鐎瑰矁绂?3,28)`閵嗗倹鐦挧娑楄厬闁絽鎶氭潻娑樺瀹稿弶妲?87 楠炶泛褰?800閿涘畭best_lap=3`閿涙稑鐣挧娑樻姎 `remaining=0`閿涘瞼顑囨稉澶婃箑娴犲秴褰?800閵?

**缁?2 妞ょ櫢绱癙PO 缂侇叀顔勯弮鎯邦嚦缁嬪娲伴弽鍥偓鈧崶?cp=4**

`train_ppo.py`閿?

1. 閺傛澘顤冨Ο鈥虫健缁?`restore_curriculum(extra, default_floor)`閿涘奔绮?checkpoint extra 鐠囪褰?`target_progress`閿涘牆鍚嬬€硅妫惃?`target_cp`閿涘鈧梗curriculum_floor`閵嗕梗curriculum_successes`閵嗕梗curriculum_failures`閵嗗倹妫?checkpoint 缂傞缚顓搁弫鐗堟娴?0 瀵偓婵绱濇担鍡曠箽閻ｆ瑥鍑￠張澶屾窗閺嶅洢鈧?
2. 閺傛澘顤?`sync_curriculum_extra()` 娑?`save_checkpoint(path)`閿涘苯娲撴径?`agent.save(...)` 閸忋劑鍎撮弨閫涜礋 `save_checkpoint(...)`閿涘奔绻氱拠浣烘窗閺嶅洢鈧椒绗呴梽鎰嫲娑撱倓閲滅拋鈩冩殶闂?checkpoint 娣囨繂鐡ㄩ妴?
3. 缂侇叀顔勯弮鍓佹暏 `restore_curriculum` 鐟曞棛娲?`env.target_progress` / `env.target_cp` 閸滃奔绗佹稉顏囶吀閺佹澘娅掗敍灞借嫙閹垫挸宓?`Resumed curriculum: ...`閵?

**妞ゅ搫鐢崣鎴犲箛閻ㄥ嫮顑囨稉澶夐嚋闂傤噣顣介敍鍫濆斧闂団偓濮瑰倹婀崚妤嬬礆**

閸樼喍鍞惍浣告躬閺呭楠囬崪灞芥礀闁偓閺冨爼鍏橀弰?*閸忓牅绻氱€涙ǜ鈧礁鎮楀〒鍛存祩鐠佲剝鏆熼崳?*閿涙碍妾电痪褎妞?checkpoint 闁插苯鐡ㄩ惃鍕Ц `successes=3`閿涘瞼鐢荤拋顓炴倵娑撯偓濞嗏剝鍨氶崝鐔锋皑娴兼氨鐝涢崚璇插晙閺呭楠囬敍娑樻礀闁偓閺冭泛鐡ㄩ惃鍕Ц `failures閳?`閿涘瞼鐢荤拋顓炴倵娑撯偓濞嗏€炽亼鐠愩儱姘ㄦ导姘辩彌閸掕鍟€閸ョ偤鈧偓閵嗗倸鍑￠弨閫涜礋娣囨繂鐡ㄩ崜宥呯秺闂嗚绱濋獮鑸靛Ω瑜版挻妞傞惃鍕偓鐓庡礋閻欘兛绱剁紒娆愭）韫囨鐡у▓?`success_number` / `consecutive_successes`閵?

**閺傛澘顤冮崶鐐茬秺濞村鐦敍鍧剅l_review_test.py`閿涘苯娼庨張顏囩箥鐞涘矉绱?*

- `test_finish_frame_direct_jump`閿涙艾鎶氭惔?A閿涘本鏌囩懛鈧?progress=87閵嗕礁婀€婵傛牕濮抽崥鍫ｎ吀 2400閿涘牊鐦￠崷?800閿涘鈧购ewards finish=12000閵嗕線鍣告径宥囩矒閻愮懓鎶?reward=0閵?
- `test_finish_frame_after_lap3`閿涙艾鎶氭惔?B閿涘苯鎮撴稉濠冩焽鐟封偓閿涘矂鍣搁悙褰掔崣鐠囦胶顑囨稉澶婃箑閸欘亣顓?800閵?
- `test_finish_frame_custom_mode`閿涙瓭ustom 濡€崇础娑撳鎮撻弽?progress=87 娑?finish 閸掑棝鍣?> 0閵?
- `test_curriculum_checkpoint_round_trip`閿涙氨婀＄€圭偘绻氱€涙ê鑻熼崝鐘烘祰 PPO checkpoint閿涘本鏌囩懛鈧?target=8 / floor=4 / successes=2閿涙稒妫弽鐓庣础 `{"target_progress": 8}` 娣囨繄鏆€閻╊喗鐖ｆ担鍡氼吀閺佹澘缍婇梿璁圭幢缁?extra 閺?`target=None`閵嗕梗floor=4`閿涙稑鑻熼弬顓♀枅缂侇叀顔勯崥搴″晙閹存劕濮涙稉鈧▎鈥冲讲鏉堟儳鍩岄弲瀣獓闂冨牆鈧鈧?

**閺堫亜鐣幋鎰畱婢舵牠鍎存灞炬暪**

闂団偓濮瑰倷鑵戦惃鍕⒈妞ょ懓顦婚柈銊╃崣閺€鑸垫拱濞?*閺堫亣鍏橀幍褑顢?*閿涘苯娲滄稉鐑樼梾閺堝澧界悰灞戒紣閸忓嚖绱?

1. `evaluate_ppo.py --full-race` 娑?`evaluate.py --full-race` 閻ㄥ嫭妫╄箛妤侇梾閺屻儯鈧?
2. 濮濓絽绱＄拋顓犵矊閸忋儱褰涢惃鍕ㄢ偓婊勬缁狙冨煂 8 閳?娣囨繂鐡?閳?姒涙顓荤紒顓☆唲閳ユ繄顏崚鎵伂妤犲矁鐦夐妴?

閸氼垰濮╅崜宥堫嚞閸忓牐绐囬敍?

```powershell
cd ReinforceLearning\src
python -m py_compile config.py observation.py reward.py ppo_agent.py train_ppo.py train.py evaluate.py evaluate_ppo.py fixed_mgba_env.py enviroment.py retro_env.py demonstration.py agent.py rl_review_test.py
python rl_review_test.py
```

缁楊兛绨╅幍鐧哥礄缁?3閵? 妞ょ櫢绱氶棁鈧憰浣烘埂鐎?mGBA閿涘苯鎮撻弽铚傜贩鐠ф牕鍙挎径鍥ㄥ⒔鐞涘矁鍏橀崝娑氭畱閻滎垰顣ㄩ妴?

#### 閺堫剚顐奸弨纭呯箻閹槒顫嶉敍?026-11-28閿?

閺堫剝濡幎濠冩拱鏉烆喗澧嶉張澶嬫暭閸斻劍瀵滈弬鍥︽濮瑰洦鈧紮绱濇笟澶哥艾娑撯偓濞嗭紕婀呴崗銊ｂ偓鍌氬闂堫澀琚辨稉顏勭毈閼哄倹妲哥拠锔剧矎鐠佹澘缍嶉敍灞炬拱閼哄倸褰ч崚妤佺閸楁洖鎷版宀冪槈閻樿埖鈧降鈧?

**妤犲矁鐦夐悩鑸碘偓渚婄窗閸忋劑鍎撮弨鐟板З閸у洦婀潻鎰攽妤犲矁鐦夐妴?* 閺堫剛骞嗘晶鍐╃梾閺?shell 閹?Python 閹笛嗩攽閸忋儱褰涢敍瀹峱y_compile`閵嗕礁宕熼崗鍐╃ゴ鐠囨洖鎷板Ο鈩冨珯閸ｃ劏浠堢拫鍐厴閺堫亣鍏橀幍褑顢戦妴鍌欑瑓閺傚洦澧嶉張澶愵暕閺堢喓绮ㄩ弸婊堝厴閺勵垵顕版禒锝囩垳閹恒劍绱ㄩ敍灞肩瑝閺勵垰鐤勫ù瀣ㄢ偓?

**閹稿鏋冩禒鑸电湽閹?*

1. `config.py`
   - `MAX_CONSECUTIVE_STEERING` 1 閳?3閿涘牆甯弶?1 濞喡ゆ祮閸氭垵鎮楃亸浣诡劥鏉烆剙鎮滈敍灞介泦闁挸鐔€閺堫剚妫ゅ▔鏇⑩偓姘崇箖閿涘鈧?
   - `REWARD_WEIGHTS["repeat_action"]` -100.0 閳?-0.5閿涘牆甯弶銉ょ濞嗭繝鍣告径宥堟祮閸氭垹缍掗崚鍡楀竾鏉╁洦鏆ｉ柆鎾绘，閻?+400閿涘鈧?
   - `POLICY_EXPLORATION_MIX` 0.50 閳?0.02閿涙稒鏌婃晶?0.10 閳?0.02 閻?10000 濮濄儵鈧偓閻忣偄鎷?`exploration_mix()` 閸戣姤鏆熼妴?
   - `REFERENCE_REWARD` 閺傛澘顤?`lap=800`閵嗕梗finish=12000`閿涘牆甯弶?reference 濡€崇础鐎瑰矁绂屾潻鏂挎礀 0閿涘瞼鐡ラ悾銉︾梾閺堝鍟跨痪鍨З閺堢尨绱氶妴?

2. `observation.py`
   - 閺傛澘顤?`RaceProgressTracker`閿涙碍瀵滈崷鍫熸殶閸滃矁绻冮梻銊┿€庢惔蹇曠柈鐠伮ょ箻鎼达讣绱濈憴锝呭枀 `(lap=1, cp=28)` 鐞氼偆鐣婚幋?57 閻ㄥ嫯娅勯崑鍥儲閸楀浄绱濋獮鎯邦洬閻╂牞鐑︾敮褌绗岄崐鎺曟簠鐠恒劎鍤庨妴?
   - 閺傛澘顤?`progress_report()`閿涙矖race_progress()` 娣囨繄鏆€娑撳搫甯慨瀣槚閺傤厼鍤遍弫鏉胯嫙閸?docstring 閺嶅洦鏁炴稉宥呭讲閻劋绨拋鈥冲瀻閵?

3. `reward.py`
   - `_baseline()` 娑撳秴鍟€閹?prestart 鐠囩粯鏆熼敍鍫濐洤 `lap=2005`閿涘缍嬮張澶嬫櫏鏉╂稑瀹抽妴?
   - 閺傛澘顤?`_consume_start_reward()`閿涘tart 婵傛牕濮抽崣顏勫絺娑撯偓濞喡扳偓?
   - 鐎瑰矁绂岀敮褏骞囬崷銊ょ瘍閺囧瓨鏌婃潻娑樺楠炶泛鍟撻崗?`info["progress"]`閿涘牅鎱?86 閳?87閿涘鈧?
   - reference 閸掑棙鏁崷鍫濐殯閸旇鲸鏁兼稉鍝勫涧閸欐垶婀拋鈥愁殯閻ㄥ嫬婀€閺佸府绱濈€瑰矁绂岄崣锕€褰?12000閵?
   - `self.ended` 閺冣晠鈧偓閺冩湹绮涙潻鏂挎礀 `info["progress"]`閿涘矂鍣告径宥囩矒閻愮懓鎶氭稉宥呭閸掑棎鈧?

4. `ppo_agent.py`
   - `act()` 閸愬磭鐡ラ崜宥呮彥閻撗冨З娴ｆ粌宸婚崣鎻掑煂 `_pending_history`閿涘畭store()` 娴ｈ法鏁ょ拠銉ユ彥閻撗嶇礉娣囶喖顦?rollout 娑擃厺绗傛稉鈧崝銊ょ稊闁挎瑤缍呴妴?
   - `behavior_logits` / `evaluate_actions` 閺傛澘顤?`mix` 閸欏倹鏆熼敍瀹峴et_exploration_mix()` 閺€顖涘瘮閹?rollout 閸愯崵绮ㄩ幒銏㈠偍濮ｆ柧绶ラ妴?
   - 绾喖鐣鹃幀褑鐦庢导鐗堟暭鐠?`model_logits`閵?
   - `compute_gae` 閺傛澘顤冮悪顒傜彌閻?`episode_ends`閿涙瓪dones` 閸欘亝甯堕崚?TD 閻╊喗鐖ｉ敍瀹峞nds` 閹貉冨煑闁帒缍婇幋顏呮焽閿涘矂浼╅崗宥嗗焻閺?episode 閻ㄥ嫪绱崝鍨偓鍏肩濠曞繐鍩屾稉瀣╃鐏炩偓閵?

5. `train_ppo.py`
   - 閺傛澘顤?`policy_reset_required()`閿涙瓪--bc-init` 閺冩湹绗夐崘宥囨暏閸斻劋缍旈崗鍫ョ崣鐟曞棛娲婇弫娆忕瑎閸斻劋缍旀径娣偓?
   - 閺傛澘顤?`restore_curriculum()` 娑?`save_checkpoint()`閿涘矁顕崇粙瀣窗閺嶅洢鈧椒绗呴梽鎰┾偓浣界箾缂侇厽鍨氶崝?婢惰精瑙︾拋鈩冩殶闂?checkpoint 娣囨繂鐡ㄩ崪灞句划婢跺稄绱濇穱顔碱槻缂侇叀顔勯柅鈧崶?cp=4閵?
   - 閺呭楠囨稉搴℃礀闁偓閺€閫涜礋娣囨繂鐡ㄩ崜宥呯秺闂嗘儼顓搁弫鏉挎珤閿涘矂浼╅崗宥囩敾鐠侇厼鎮楁稉鈧銉ユ皑閸愬秵顐奸弲瀣獓閹存牕娲栭柅鈧妴?
   - 濮ｅ繋閲?rollout 瀵偓婢舵潙鍠曠紒鎾茬濞嗏剝甯扮槐銏＄槷娓氬绱遍幋顏呮焽娑撳海婀＄€圭偟绮撳銏犲隘閸?bootstrap閿涙稒妫╄箛妤佹煀婢?`progress`閵嗕梗frame_start`閵嗕梗frame_end`閵嗕梗curriculum_reward`閵?

6. `train.py` / `evaluate.py`閿涘湒QN閿?
   - 娑撳顦?`agent.network.action_history_size` 閺€閫涜礋 `agent.online.action_history_size`閿涘奔鎱ㄦ径宥嗩劀瀵繐鍙嗛崣?`AttributeError`閵?
   - 瀵洖鍙?`bootstrap` 閸欐﹢鍣洪敍灞藉隘閸掑棛婀＄€圭偟绮撳顫瑢閺冨爼妾?閸椻€茬秶閹搭亝鏌囬妴?
   - 鐠囧墽鈻奸弲瀣獓娑撳骸娲栭柅鈧弮鑸电缁?replay閿涘矂浼╅崗宥嗚穿閸氬牅绗夐崥宀勬▉濞堢數娈戠紒鍫燁剾鐠囶厺绠熼妴?
   - `evaluate.py` 閺傛澘顤?`--full-race`閿涘本妫╄箛妤佹煀婢?`max_lap`閵嗕梗max_progress`閵嗕梗finished`閵嗕梗game_time`閵?

7. `agent.py`
   - `ReplayBuffer.clear()`閵?

8. `evaluate_ppo.py`
   - 閺傛澘顤?`--full-race`閿涙稒妫╄箛妤佹煀婢?`max_lap`閵嗕梗max_progress`閵嗕梗finished`閵嗕梗game_time`閵?
   - 閹恒垻鍌ㄥВ鏂剧伐娑撳秴鍟€娴ｆ粈璐熼崝鐘烘祰閸忕厧顔愰幀褏鈥栭弽锟犵崣閿涘牏鈥樼€规碍鈧嗙槑娴奸绗夋担璺ㄦ暏鐎瑰喛绱氶妴?

9. `fixed_mgba_env.py` / `enviroment.py` / `retro_env.py`
   - 鐠囧墽鈻奸崚銈呯暰缂佺喍绔撮弨纭咁嚢 `reward.progress_tracker.progress`閿涘奔绗佹稉顏勬倵缁旑垰鍙￠悽銊ユ倱娑撯偓婵傛绻樻惔锔衡偓?
   - `info` 閺傛澘顤?`progress`閵嗕梗lap`閵嗕梗cp`閿涙矤ixedmgba 妫版繂顦荤拋鏉跨秿 `frame_start`閵嗕梗frame_end`閵嗕梗frames_executed`閵嗕梗curriculum_reward`閵?

10. `demonstration.py`
    - 瑜版洖鍩楅弮璺哄晸閸?`action_names`閿涘奔绌舵禍搴㈠瘻鐠囶厺绠熼弰鐘茬殸閼板奔绗夐弰顖涘瘻缂傛牕褰块妴?
    - 鐠侇厾绮岄弮鏈垫丢瀵啳绉洪悾宀€鍌ㄥ鏇炶嫙缂佺喕顓搁崣顖涙Ё鐏忓嫬濮╂担婊勬殶闁插繈鈧?

11. 閺傛澘顤?`rl_review_test.py`
    - 14 娑擃亞顬囩痪鎸庣ゴ鐠囨洩绱濇稉宥呮儙閸斻劍膩閹风喎娅掗敍姘崇箻鎼达箒銆冮妴浣界儲鐢佲偓涔竢estart/閸婃帟婧呴妴浣规殌鐢牐寤烘潻鐟版礀閺€淇扁偓涓烝E 鏉堝湱鏅妴浣瑰赴缁便垽鈧偓閻忣偁鈧赋PO 閸愯崵绮ㄧ純鎴犵捕濮掑倻宸煎В鏂烩偓涓廞N 閸忋儱褰涢妴浣稿З娴ｆ粌鍘涙宀勫櫢缂冾喓鈧礁顨涢崝鍗炵唨缁捐￥鈧胶绮撻悙鐟版姎娑撱倗顫掔敮褍绨妴涔stom 濡€崇础閵嗕浇顕崇粙?checkpoint 瀵扳偓鏉╂柣鈧?

**娴兼ê鍘涙径鍕倞閻ㄥ嫪琚辨い鐧哥礄閺堫剚顐奸棁鈧Ч鍌滎儑 1閵? 妞ょ櫢绱?*

1. 缂佸牏鍋ｇ敮褑绻樻惔锔跨瑢闁插秴顦查崷鍫濐殯閸旀唻绱扮€瑰矁绂岀敮褎娲块弬鎷岀箻鎼达讣绱?7閿涘绱濋崷鍫濐殯閸斿崬褰ч崣鎴炴弓鐠佲€愁殯閻ㄥ嫬婀€閺佸府绱欑粭顑跨瑏閸﹀牆鎮庣拋?800閿涘绱濈€瑰矁绂屾總鏍уС閸楁洜瀚崣鎴滅濞嗏槄绱?2000閿涘绱濋柌宥咁槻缂佸牏鍋ｇ敮褌绗夐崝鐘插瀻閵?
2. PPO 鐠囧墽鈻奸惄顔界垼閿涙矮绻氱€涙ê鑻熼幁銏狀槻閻╊喗鐖ｉ妴浣风瑓闂勬劕鎷版稉銈勯嚋鐠佲剝鏆熼敍娑欐＋ checkpoint 缂傞缚顓搁弫鐗堟娴?0 瀵偓婵绲炬穱婵堟殌瀹稿弶婀侀惄顔界垼閿涙稐绮犻梿鎯邦唲缂佸啩绮涙禒?cp=4 瀵偓婵鈧?

**瀹歌尙鐓￠張顏堢崣鐠囦線顥撻梽?*

1. `rl_review_test.py`閵嗕梗ppo_test.py`閵嗕梗dqn_test.py` 閸у洦婀潻鎰攽閵?
2. 濞村鐦弬顓♀枅閹稿鏌婇幒鈺冪垳鐠囶厺绠熼敍鍫濆帒鐠佹瓕绻涚紒?3 濞嗏€虫倱閸氭垼娴嗛崥鎴礆閺€鐟板晸閿涘苯褰查懗鎴掔瑢 `racing_action_indices()` 鐎圭偤妾崣顏勬儙閻劑鍎撮崚鍡楀З娴ｆ粎绮嶉崥鍫滅瑝娑撯偓閼锋番鈧?
3. 閸婃帟婧呯捄銊у殠閻?tracker 鐠囶厺绠熺仦鐐村腹閺傤叏绱濋弫娆忕瑎鏉炪劏鎶楅張顏勭箑鐟曞棛娲婇妴?
4. 缂佸牏鍋ｇ敮褑顓搁崚鍡曠瑢鐠囧墽鈻奸幁銏狀槻閻ㄥ嫬顦婚柈銊╃崣閺€璁圭礄`--full-race` 閺冦儱绻斿Λ鈧弻銉ｂ偓浣规缁狙€鍟嬫穱婵嗙摠閳帞鐢荤拋顓狀伂閸掓壆顏敍澶嬫弓閹笛嗩攽閵?

**閸氼垰濮╁Λ鈧弻銉┿€庢惔?*

```powershell
cd ReinforceLearning\src
python -m py_compile config.py observation.py reward.py ppo_agent.py train_ppo.py train.py evaluate.py evaluate_ppo.py fixed_mgba_env.py enviroment.py retro_env.py demonstration.py agent.py rl_review_test.py
python rl_review_test.py
```

閸忋劎璞㈤崥搴″晙鏉╂稓顑囨禍灞惧閿涘牏顑?3閵? 妞ょ櫢绱氶敍宀勫亝娑撱倝銆嶉棁鈧憰浣烘埂鐎?mGBA閵?

#### 鏉烆剙鎮滈崥搴ｇ叚閸旂娀鈧喍绗岀拠鍓р柤閸忋劎鈻奸梼鑸殿唽閿?026-11-28閿涘本鏌婃稉鈧潪顕嗙礆

**妤犲矁鐦夐悩鑸碘偓渚婄窗娴狅絿鐖滄稉搴ｎ瀲缁炬寧绁寸拠鏇炲嚒閸愭瑥鍙嗛敍灞肩稻濞屸剝婀侀幍褑顢戞禒璁崇秿閸涙垝鎶ら妴?* 閺堫剛骞嗘晶鍐х矝閺?shell/Python 閸忋儱褰涢妴鍌欑瑓闂堛垺澧嶉張澶岀波鐠佺儤娼甸懛顏堟鐠囪鍞惍浣瑰腹濠曟柣鈧倷缍橀柇顔绘娑擃厸鈧粈绗傛潪顔煎嚒鐎圭偞绁撮柅姘崇箖閳ユ繄娈戦弰顖欑稑闁絼鏅堕惃鍕箥鐞涘瞼绮ㄩ弸婊愮礉閹存垶妫ゅ▔鏇烆槻閻滆埇鈧?

**娑撯偓閵嗕浇娴嗛崥鎴濇倵閸旂娀鈧?0.2 缁?*

1. `config.py`
   - 閺傛澘顤?`POST_TURN_ACCEL_SECONDS = 0.2`閵嗕梗TURN_ACTIONS`閿涘牆娲撶粔宥堟祮閸氭埊绱氶妴涔CTION_DURATION_RULE_VERSION = 2`閵?
   - `FIXED_ACTION_DURATIONS["accelerate"]` 娴犲秳璐?0.8閵?
   - 閺傛澘顤冮崗鍙橀煩閸戣姤鏆?`resolve_action_duration(action, previous_action)` 娑?`action_frames(duration)`閵?
2. 娑撳閲滈崥搴ｎ伂閿涘潉fixed_mgba_env.py`閵嗕梗enviroment.py`閵嗕梗retro_env.py`閿?
   - 閺傛澘顤?`self._last_executed_action`閿涘苯婀?`__init__` 娑?`reset()` 闁插本绔荤粚鎭掆偓?
   - 閺冨爼鏆遍崷銊ュ繁閸掓儼鎹ｅ銉︽禌閹?*娑斿鎮?*閹靛秷袙閺嬫劧绱濋崣顏勬躬鐎圭偤妾幍褑顢戦崝鐘烩偓鐔剁瑬娑撳﹣绔寸€圭偤妾崝銊ょ稊娑撻缚娴嗛崥鎴炴閸?0.2 缁夋帇鈧?
   - 閹存劕濮涢幍褑顢戦崥搴㈠閸愭瑥鍙嗛崢鍡楀蕉閿涙矖info` 閺傛澘顤?`requested_frames`閵嗕梗previous_action`閿涘畺ixedmgba 閸欙附婀?`frames_executed`閵?
3. 閺冦儱绻?
   - `train_ppo.py` 閻ㄥ嫬濮╂担婊冩倳閺嶅洨顒烽弨閫涜礋閸欘亜鎯堥崝銊ょ稊閸氬稄绱濇稉宥呭晙閹?`:0.80s`閿涘苯鐤勯梽鍛闂€鍨礋閸掓顔囪ぐ鏇幢閸氾箑鍨В蹇旑劄閸旂娀鈧喖鍏樻导姘▔缁€鐑樺灇 0.8 缁夋帇鈧?
   - PPO 鐠侇厾绮屾稉搴ょ槑娴肩増妫╄箛妤佹煀婢?`requested_frames`閵嗕梗frames_executed`閵嗕梗previous_action`閵?
4. checkpoint
   - PPO 娑?DQN 閻ㄥ嫬鍘撻弫鐗堝祦閸愭瑥鍙?`action_duration_rule_version` 閸?`post_turn_accel_seconds`閵?
   - PPO 濮濓絽绱＄紒顓☆唲娑?`evaluate_ppo.py` 閸欐垹骞囩憴鍕灟閻楀牊婀版稉宥呮倱閺冨墎娲块幒銉﹀Г闁挎瑱绱濋懓灞肩瑝閺勵垱瀣侀弮褎妞傞梹鑳潐閸掓瑥骞撶拠鍕瀻閵?

鐢勬殶閹恒劍绱ㄩ敍姝歳ound(0.2 鑴?59.7275) = 12`閵嗕梗round(0.6 鑴?59.7275) = 36`閵嗕梗round(0.8 鑴?59.7275) = 48`閵嗗倽绻栭弰顖滃嚱缁犳婀抽敍?*鐎圭偤妾幐澶愭暛閺勵垰鎯侀惇鐔烘畱娣囨繃瀵旀禍?12 鐢囨付鐟曚礁婀?mGBA 娑撳﹪鐛欑拠?*閵?

**娴滃被鈧椒绗侀崷鍫濈暚鐠ф稖顫︾拠鍓р柤鐠佺増鍨氭径杈Е**

閺傛澘顤冨Ο鈥虫健 `curriculum.py`閿涘PO 娑?DQN 閸忚京鏁ら敍?

1. `phase` 閸掑棔璐?`checkpoint` 娑?`full_race`閵嗗倹甯夐幓?84 閸氬氦绻橀崗銉ュ弿缁嬪妯佸▓纰夌礉`target` 閸欐ü璐?`None`閿涘瞼骞嗘晶鍐╁祦濮濄倕鍙ч梻顓燁梾閺屻儳鍋ｉ幓鎰缂佸牊顒涢妴?
2. `is_success()`閿涙瓪reason == "finish"` 閻╁瓨甯寸拋鈩冨灇閸旂噦绱遍崗銊р柤闂冭埖顔岄崗鏈电铂閹懎鍠屾稉鈧瀣╃瑝缁犳绱卞Λ鈧弻銉у仯闂冭埖顔岄崣顏呮箒`缂佸牊顒涙稉鏃囨彧閺嶅樃閹靛秶鐣婚幋鎰閿涘本鍩呴弬顓熸娑撳秶鐣婚敍鍫濆祮娴ｅ灝鎮撴稉鈧銉ㄧ箻鎼达箒绉烘潻鍥︾啊闂冨牆鈧》绱氶妴?
3. `record()` 鐠愮喕鐭楁潻鐐电敾閹存劕濮?婢惰精瑙︾拋鈩冩殶閵嗕焦妾电痪褋鈧礁娲栭柅鈧敍娑樺弿缁嬪妯佸▓闈涘涧鐠佲剝鏆熼敍灞肩瑝娴溠呮晸閺傜増鏆熼崐鑲╂窗閺嶅洢鈧?
4. `to_extra()` / `restore()`閿涙矮绻氱€涙ê鎷伴幁銏狀槻 `curriculum_phase`閵嗕辜arget閵嗕公loor閵嗕椒琚辨稉顏囶吀閺佽埇鈧倹妫?checkpoint 缂傞缚顓搁弫棰佺矤 0 瀵偓婵绱遍惄顔界垼 88 閺勭姴鐨犳稉鍝勫弿缁嬪妯佸▓鐐光偓?
5. `train_ppo.py` 娑?`train.py` 閻ㄥ嫯顕崇粙瀣瀻閺€顖氬弿闁劍鏁肩拫鍐嚉濡€虫健閿涘苯鍨归幒澶夌啊閸樼喐娼甸崘鍛颁粓閻ㄥ嫭妾电痪?閸ョ偤鈧偓娴狅絿鐖滈妴?

閸氬本妞傛穱顔碱槻娴滃棗甯€圭偟骞囬惃鍕娑擃亪銆庢惔蹇涙晩鐠囶垽绱伴弲瀣獓閸滃苯娲栭柅鈧柈鑺ユЦ閸忓牅绻氱€涙ǜ鈧礁鎮楀〒鍛存祩鐠佲剝鏆熼敍灞筋嚤閼?checkpoint 闁插苯鐡ㄩ惃鍕Ц閸掓碍寮ч惃?3閵嗗倻骞囬崷銊ュ帥瑜版帡娴傞崘宥勭箽鐎涙ǜ鈧?

**娑撳鈧礁鍙嗛崣锝埶夋鎰剁礄闁劌鍨庣€瑰本鍨氶敍?*

- PPO `--episodes`閿涙俺鎻崚棰佺瑐闂勬劖妞傛稉宥呭晙閻╁瓨甯?break閿涘本鏁兼稉鍝勫帥鐎靛綊娼粚铏圭处閸愭彃灏崑?GAE 娑撳孩娲块弬甯礉閸愬秳绻氱€涙ê鑻熼柅鈧崙鎭掆偓?
- DQN閿涙碍妫╄箛妤佹煀婢?`grad_updates`閿涘牏鐤拋鈩冾潽鎼达附娲块弬鐗堫偧閺佸府绱氭稉?`replay_size`閿涘牆娲栭弨鐐潨婢堆冪毈閿涘绱濋崶鐘辫礋鐠囧墽鈻奸崚鍥ㄥ床娴兼碍绔荤粚鍝勬礀閺€鐐潨閵?

**閺堫亜鐣幋鎰畱闁劌鍨庨敍鍫ユ付鐟曚礁顩х€圭偠顕╅弰搴礆**

1. 缁€鐑樻殌鐠囶厺绠熼弰鐘茬殸**閺堫亜浠?*閵嗕繖demonstration.py` 娴犲秴褰уΛ鈧弻銉х椽閸欓攱妲搁崥锕佹儰閸?0閳?7閿涘本妫ゅ▔鏇炲絺閻滄壋鈧粎绱崣宄版値濞夋洑绲鹃崝銊ょ稊閸氼偂绠熷鎻掑綁閳ユ縿鈧倹瀵滈崝銊ょ稊閸氬秳绗岄幐澶愭暛鐠囶厺绠熼柌宥嗘Ё鐏忓嫨鈧焦妫紓鏍у娇閸楁洜瀚紒鐔活吀閵嗕竻C 缁夎姘﹂崜宥呮倵鏉堟挸鍤稉鈧懛瀛樷偓褔鐛欑拠渚€鍏樺▽鈩冩箒鐎圭偟骞囬妴?
2. DAgger 濮ｅ繑顒為崣顏呭絹娴溿倓绔村▎鈥冲坊閸欒尙娈戦弨鐟板З**閺堫亜浠?*閵?
3. `evaluate.py`閿涘湒QN閿涘鐨婚張顏勫閸忋儱濮╂担婊勬闂€鑳潐閸掓瑧澧楅張顒佺墡妤犲矉绱濋崣顏呮箒 PPO 娓氀冨娴滃棎鈧?

**閺傛澘顤冪粋鑽ゅ殠濞村鐦敍鍫濇綆閺堫亣绻嶇悰宀嬬礆**

- `test_post_turn_accel_duration`閿涙岸鐛欓弨鏈电稑缂佹瑧娈戞禍鏃傤潚鎼村繐鍨敍灞间簰閸?12/36/48 鐢佲偓?
- `test_curriculum_full_race_phase`閿涙碍甯夐幓?84 閳?閸忋劎鈻奸梼鑸殿唽 閳?娑撳顐?finish 閸忋劏顓搁幋鎰閿涙稖绻樻惔?87 娴ｅ棙妫?finish 娣団€冲娇閺冩湹绗夌拋鈩冨灇閸旂噦绱遍幋顏呮焽閸楀厖濞囩搾濠囨娑旂喍绗夌粻妤嬬幢闁插秴鎯庨崥搴濈矝閸︺劌鍙忕粙瀣剁幢閺?88 閺勭姴鐨犳稉鍝勫弿缁嬪鈧?
- `test_curriculum_streak_resume`閿涙氨娲伴弽?8閵嗕椒琚卞▎鈩冨灇閸旂喎鎮楁穱婵嗙摠閿涘本浠径宥呭晙閹存劕濮涙稉鈧▎鈥冲磳閸?12閵?
- 娣囶喗顒滄禍?`test_curriculum_checkpoint_round_trip`閿涙碍鏌婄悰灞艰礋娑撳绮犻梿鎯邦唲缂佸啰娈戦惄顔界垼閺?4 閼板奔绗夐弰?None閵?

**閺堚偓閸忓牐顩︽宀冪槈閻ㄥ嫪绗佹稉顏嗙波閺?*

1. 鏉烆剙鎮滈崥搴ｎ儑娑撯偓濞嗏€冲闁喕顕Ч?**12 鐢?*閿涘奔绗呮稉鈧▎锛勬纯缁惧灝濮為柅鐔镐划婢?**48 鐢?*閵?
2. 濮濓絽绱＄€瑰矁绂岄崷銊嚦缁嬪鑵?*娑撯偓鐎规俺顓告稉鐑樺灇閸?*閿涘奔绗夐崘宥呮礀闁偓閸?84閵?
3. 鏉╂瑤琚辩粔宥嗗剰閸愰潧婀垾婊嗙箻鎼?87閵嗕公inish 鐏忔碍婀崙铏瑰箛閳ユ繃妞?*娑撳秵褰侀崜宥堫吀閹存劕濮?*閵?

閸涙垝鎶ら敍?

```powershell
cd ReinforceLearning\src
python -m py_compile config.py curriculum.py observation.py reward.py ppo_agent.py train_ppo.py train.py evaluate.py evaluate_ppo.py fixed_mgba_env.py enviroment.py retro_env.py agent.py rl_review_test.py
python rl_review_test.py
python ppo_test.py
python dqn_test.py
```

**闂団偓鐟曚胶婀＄€?mGBA 閹靛秷鍏橀崑姘辨畱闁劌鍨?*閿涘牊婀板▎鈩冩弓娴溿倓绮敍?

1. 閹稿鏁鈧慨瀣姎/闁插﹥鏂佺敮?闁儲绁寸敮?閹搭亜娴樼敮褍娲撻懓鍛嚠閸氬奔绔撮崘宕囩摜鏉堝湱鏅惃鍕崣鐠囦緤绱濇禒銉ュ挤 12 鐢勬Ц閸氾妇婀℃穱婵囧瘮娴?12 鐢佲偓?
2. 閸氬奔绔寸€涙ɑ銆傞柌宥嗘杹娑撳簼姹夋稉鍝勬鏉╃喖鍣搁弨鍓ф畱鐎佃鐦弮銉ョ箶閵?
3. 閸欐妾烘禍鍝勪紣妞归箖鈹掗崗銉ュ經娑撳簼绗侀崷鍫濆讲鏉堢偓鈧呯波鐠佹亽鈧?
4. PPO/DQN 閸?1,000 濮濄儳婀＄€圭偟鐓拋顓犵矊閵嗕胶婀＄€?checkpoint 鐠囧嫪鍙婃稉搴℃倵缂侇參鏆辩拋顓犵矊閵?

#### 閸欏秴鎮滈崡宕囩矒濮濐澀绗岄崗銊︻劀婵傛牕濮抽敍?026-11-28閿?

**閼冲本娅?*閿?00 濮?PPO 绾喖鐣鹃幀褏鐡ラ悾銉ヮ敊缂傗晛鍩岄崣顏冪窗閸婃帟婧呴崣宥嗗ⅵ閵嗗倸甯崶鐘虫Ц `reward.py` 閻ㄥ嫭妫挒浣稿帳閿涙俺婧呮径鏉戝冀閸氭垶妞傞敍灞藉涧閺?`reverse_left_turn` / `reverse_right_turn` 娑撳秵澧?-20閿涘苯鍙炬禒鏍уЗ娴ｆ粓鍏橀幍锝冣偓鍌欑艾閺勵垪鈧粌鈧帟婧呴崣宥嗗ⅵ閳ユ繃鍨氭禍鍡楁暜娑撯偓娑撳秵灏愮純姘辨畱閸斻劋缍旈敍宀冣偓?`MAX_BACKWARDS_DECISIONS=20` 閸欏牐顔€鐎瑰啳鍏樺鍫濇彥缂佹挻娼崶鐐叉値閵?

**閸忓牏绫傚锝勭娑擃亙绨ㄧ€?*閿涙瓪isGoingBackwards` 閻ㄥ嫭顒滅敮绋库偓鍏兼Ц **0/8**閿涘苯寮介崥鎴濃偓鍏兼Ц **16/24**閿涘潉BACKWARDS_THRESHOLD=15`閿涘绱濇稉宥嗘Ц閳? 閹?16閳ユ縿鈧倹濡?8 瑜版挸寮介崥鎴欌偓?4 瑜版挻顒滅敮闀愯⒈娑擃亪鍏橀柨娆嶁偓?

**閺€鐟板З**

1. `config.py`
   - `TERMINATE_ON_BACKWARDS=True`閵嗕梗BACKWARDS_TERMINATION_GRACE=1`閵嗕梗BACKWARDS_TERMINATION_PENALTY=0.0`閵?
   - `REWARD_STEP_OFFSET=16.0`閿涙碍鐦″▎鈥冲枀缁涙牕顨涢崝鍗炲鐠囥儱鐖堕柌蹇嬧偓?15 閺勵垰宕熷銉︽付婢堆呯稈妞ょ櫢绱濋幍鈧禒?16 閺勵垯绻氱拠渚€娼拹鐔烘畱閺堚偓鐏忓繐鈧鈧?
2. `reward.py`閿涘澁eference 閸掑棙鏁敍?
   - 閺傛澘顤?`backwards_streak`閿涘畭reset()` 濞撳懘娴傞妴?
   - 閸欏秴鎮滄潻鐐电敾閸掓媽鎻?`GRACE` 濞嗏剝妞傞惄瀛樺复 `terminated`閿涘畭reason="backwards_terminated"`閿涘苯顨涢崝鍙樿礋 0 + offset閵嗗倸甯幐澶婂З娴ｆ粏鐪崗宥囨畱娴狅絿鐖滄稉宥呭晙閸愬啿鐣鹃幋鎰Е閵?
   - 閹碘偓閺堝娅橀柅姘劄閸滃苯鐣挧娑欘劄閻ㄥ嫯绻戦崶鐐测偓濂稿厴閸旂姳绗?`REWARD_STEP_OFFSET`閵?
   - `info` 閺傛澘顤?`isGoingBackwards`閿涘牆甯慨瀣偓纭风礆娑?`backwards_streak`閿涘奔绌舵禍搴☆嚠閻撗冪潌楠炴洝顒熼崨濠傤槻閺?8 閻ㄥ嫬鎯堟稊澶堚偓?
3. `rl_review_test.py` 閺傛澘顤冩稉銈勯嚋閻劋绶?
   - `test_backwards_termination`閿?/8 娑撳秶绮撳顫幢16/24 缂佸牊顒涙稉鏂款殯閸旇京鐡戞禍?offset閵?
   - `test_reward_steps_are_non_negative`閿涙艾婀磋ぐ?+ 閹剧偛顣鹃崥灞肩閹懎鍠屾稉瀣╃矝 閳?0閵?

**閹存垳瀵岄崝銊﹀瘹閸戣櫣娈戞稉銈勯嚋閸擃垯缍旈悽?*

1. ~~`GRACE=1` 閺冭绱濇稉銈勯嚋閸婃帟婧呴崣宥嗗ⅵ閸斻劋缍旈崣妯诲灇閼奉亝娼冮柨鐣榽 閳ユ柡鈧?**鏉╂瑦娼鑼额潶缁剧姵顒滈敍灞肩瑝閹存劗鐝?*閵嗗倸鈧帟婧呴崣宥嗗ⅵ閺?`down+B+瀹?閸欑牏閿涘牆鍩炴潪锕€鈧帟婧?+ 鏉烆剙鎮滈敍澶涚礉鏉烇箑銇旀禒宥嗘篂閸撳稄绱濋崣顏呮Ц闁喎瀹抽崣妯跨閵嗗倻绮撳銏犲涧閻婀為崥鎴炵垼韫囨绱濋幍鈧禒銉モ偓鎺曟簠娑撳秳绱扮悮顐ょ矒濮濐潿鈧?
2. 濮ｅ繑顒為崶鍝勭暰閸旂姴鍨庢稊鐔剁窗婵傛牕濮抽垾婊冨斧閸︽壆锛堥煫顓涒偓婵勨偓鍌欑鐏炩偓缁?430 濞嗏€冲枀缁?鑴?16 閳?6900閿涘矁鈧苯鐣挧?12000閵嗕椒绗侀崷鍫濇値鐠侊紕瀹?17000閵嗗倽瀚㈢粵鏍殣鐎涳缚绱扮壕銊ㄥ紦閼板奔绗夐弰顖涘腹鏉╂冻绱濋崗鍫ユ `REWARD_STEP_OFFSET`閵?

**閺堫剚顐兼穱顔筋劀閿涘牆鎮撻弮銉礉閻劍鍩涢幐鍥у毉閿?*

1. 閹存垶娓堕崚婵堟暏 `is_direction_forward()` 閸掋倕寮介崥鎴犵矒濮濐澁绱濇担鍡氼嚉閸戣姤鏆熼崠鍛儓 `signed_speed >= 0`閿涘奔绱伴幎濠冾劀鐢鈧帟婧呴敍鍫ｆ簠婢跺瓨婀為崜宥冣偓渚€鈧喎瀹虫稉楦跨閿涘缍嬮幋鎰冀閸氭垵鑻熺粩瀣祮缂佸牊顒涢妴鍌氬嚒閺€閫涜礋閸欘亞婀?`isGoingBackwards > BACKWARDS_THRESHOLD`閵?
2. 濞村鐦弬鏉款杻娑撯偓娓氬绱癭isGoingBackwards` 娑?0/8 娴?`speed=-240` 閺?*娑撳秴绶辩紒鍫燁剾**閿涘奔绗栭崣宥呮倻缂冩矮绮涢悡褍鐖堕崣鎴炴杹閵?
3. 閺冄呮畱閹稿濮╂担婊嗙湲閸忓稄绱檂action not in REVERSE_TURN_ACTIONS`閿涘鍑¤ぐ璇茬俺閸掔娀娅庨敍灞藉祮閸婃帟婧呮稊鐔剁瑝閸愬秴鍘ょ純姘モ偓?00 濮濄儱顢欑紓鈺冩畱閻喐顒滈崢鐔锋礈閺勵垪鈧粌鈧帟婧呴崣宥嗗ⅵ閼充粙浼╁鈧?-20 娑撴棁鍏樿箛顐︹偓鐔虹波閺夌喎娲栭崥鍫氣偓婵勨偓?

**閺堫亝澧界悰?*閿涙碍婀伴悳顖氼暔娴犲秵妫ら幍褑顢戦崗銉ュ經閿涘本鏌婃晶鐐寸ゴ鐠囨洘婀潻鎰攽閵?

#### 閹稿鈧粌鍙忓?+ 閺堟繂鎮滈柨娆掝嚖閸楀磭绮撳鈶┾偓婵嬪櫢鐠嬪啫顨涢崝鍗炴槀鎼达讣绱?026-11-28閿?

**閺嶇顕紒鎾寸亯**閿涙矮绗傛稉鈧銉ф畱娑撱倖娼憰浣圭湴闁棄褰х€瑰本鍨氭禍鍡曠閸楀鈧?

1. offset 閸欘亜濮為崷銊よ⒈閺壜ょ箲閸ョ偠鐭惧鍕瑐閿涘畭finished/aborted` 娑?`too_many_wall_hits` 娑撱倖娼禒宥嗘Ц閸樼喎顫愰崪灞解偓绗衡偓?
2. 缂冩岸銆嶆禒宥勮礋 `terrain=-15`閵嗕梗backwards=-20`閵嗕梗wall=-2`閿涘苯鎮撴稉鈧敮褍褰旈崝鐘叉倵 `16-35=-19`閿涘奔绗夋穱婵婄槈娑撶儤顒滈妴?
3. 閺冨爼妫跨純?`-1.0/-0.5` 閸欘亜婀?`race_state==115`閿涘湵ime Trial閿涘袝閸欐埊绱漅ace 濡€崇础閹躲儱鎲?`113`閿?*娴犲孩婀悽鐔告櫏鏉?*閵?

**閺堫剚顐肩拫鍐╂殻**

1. 缂冩岸銆嶉弫缈犵秼缂傗晛鐨敍姝歸all=-0.5`閵嗕梗terrain=-0.5`閵嗕梗backwards=-0.5`閵嗕梗time=-0.01`閵嗕梗time_fast=-0.005`閵?
2. `REWARD_STEP_OFFSET` 16.0 閳?2.0閵嗗倹娓堕崸蹇撴倱閺冨墎缍?`0.5+0.5+0.5+0.01=1.51`閿涘畭2.0-1.51=0.49>0`閵?
3. offset 鐞涖儵缍堥崚?`finished/aborted` 娑撳孩鎸掓晶娆愬絹閸撳秶绮撳顫⒈閺壜ょ熅瀵板嫸绱濋悳鏉挎躬閸ユ稒娼潻鏂挎礀鐠侯垰绶炴稉鈧懛娣偓?
4. 绾俱劏寮撴搴ㄦ珦婢堆冪畽娑撳妾烽敍?30 濞嗏€冲枀缁?鑴?2 = 860閿涘矁绻欐担搴濈艾鐎瑰矁绂?12000閿涘牊妫崐?16 閺冩湹璐?6900閿涘苯宓勯梽鈺嬬礆閵?
5. `test_reward_steps_are_non_negative` 閺€閫涜礋娴犲酣鍘ょ純顔藉腹鐎靛吋娓堕崸蹇斿剰閸愮绱濋獮鑸垫焽鐟封偓 `offset 鑴?430 < finish`閵?

**娣囨繄鏆€娑撳秴褰?*閿涙瓪TERMINATE_ON_BACKWARDS=True` + `GRACE=1`閿涘苯褰ч惇?`isGoingBackwards > 15`閿涘苯鈧帟婧呴崣宥嗗ⅵ娑撳秳绱扮悮顐ヮ嚖閺夆偓閿涙稓绮撳銏☆劄閸欘亜褰?offset閵?

#### 閺€閫涜礋缁绢垱顒滈崥鎴濐殯閸旀唻绱?026-11-28閿?

**閸斻劍婧€**閿涙艾褰х憰?return 闁插苯鐡ㄩ崷銊ㄧ妞ょ櫢绱濈亸鍙樼窗娴溠呮晸閳ユ粌寮藉锝勭瘍閹峰じ绗夐崚鐗堟纯妤傛ê顨涢崝鎲嬬礉娑撳秴顩ч幒澶娿仈閼奉亝娼冮垾婵堟畱鐏炩偓闁劍娓舵导妯糕偓鍌氬涧鐟曚浇绻曢張澶婂櫤濞夋洩绱濋垾婊呮埛缂侇厾甯洪垾婵嗘皑閸欘垵鍏樺В鏂衡偓婊呯波閺夌喎娲栭崥鍫氣偓婵囨纯娴滃繈鈧?

**閺€瑙勭《**閿涙氨缍掗崚鍡曠瑝閸愬秵妲搁崙蹇旂《閿涘矁鈧本妲搁垾婊勫瑏娑撳秴鍩屾總鏍уС閳ユ縿鈧?

1. `REFERENCE_REWARD` 閻?`wall` / `terrain` / `time` / `time_fast` / `backwards` 閸忋劑鍎寸拋鍙ヨ礋 `0.0`閿涘牅绻氶悾娆撴暛閸氬稄绱濋弮銉ョ箶娴犲秳绱版潏鎾冲毉閸掑棝鍣洪敍澶堚偓?
2. `REWARD_STEP_OFFSET = 2.0` 娣囨繄鏆€閿涘奔绲鹃崥顐＄疅閸欐ɑ鍨氶垾婊冪摠濞茶鐔€绾偓婵傛牕濮抽垾婵撶窗鐠佲斁鈧粎鎴风紒顓⑩敋妞瑰灈鈧繀寮楅弽闂寸喘娴滃簶鈧粎绮ㄩ弶鐔锋礀閸氬牃鈧縿鈧倸鍙忕仦鈧痪?860閿涘矁绻欐担搴濈艾鐎瑰矁绂?12000閵?
3. 婵傝棄娼栭惃鍕隘閸掑棗鐣崗銊╂浆濮濓絽鎮滄總鏍уС閿涙艾褰ч張澶屾埂濮濓絾甯规潻娑崇礄鏉╁洭妫?+280閵嗕浇绻冮崷?+800閵嗕礁鐣挧?+12000閿涘澧犻懗鑺ュ瑏閸掕埇鈧?
4. `test_reward_steps_are_non_negative` 閸楀洨楠囨稉鐚寸窗
   - 閺傤叀鈻?`REFERENCE_REWARD` 闁插本鐥呴張澶夋崲娴ｆ洝绀嬮崐纭风幢
   - 閺傤叀鈻?`offset 鑴?430 < finish`閿?
   - 闁秴宸诲В蹇旑劄閻ㄥ嫭鐦℃稉?component閿涘苯娼?>= 0閵?
5. `test_backwards_termination` 閺囧瓨鏌婇敍姘偓鎺曟簠娑撳秴鍟€閹碉絽鍨庨敍灞肩稻娑旂喐瀣佹稉宥呭煂娴犺缍嶉崜宥堢箻婵傛牕濮抽妴?

**閸擃垯缍旈悽顭掔礄闂団偓鐟欏倸鐧傞敍?*閿涙艾銇戦崢缁樻寬婢?閸︽澘鑸版繅鎴濊埌閸氬函绱濈粵鏍殣閸欘垵鍏橀梹鎸庢埂閸︺劏宕忛崷棰佺瑐閹便垺鍙冮煫顓溾偓鍌氱暊閹峰じ绗夐崚鎷岀箖闂傘劌顨涢崝鎲嬬礉閹碘偓娴犮儰绗夋导姘Ц閺堚偓娴兼袙閿涘奔绲炬导姘躬閺冣晜婀℃径褔鍣洪崙铏瑰箛閵嗗倽瀚?500 濮濄儱鎮楃涵顔款吇閿涘苯褰查柅澶婁粵濞夋洘妲搁幎濞锯偓婊冪暔閸忋劏顢戞す鍨涒偓婵囨暭娑?*濮濓絽鎮滅亸蹇擃殯閸?*閿涘牆顩уВ蹇旑劄 +0.05 婵傛牕濮抽張顏呮寬婢ф瑱绱氶敍宀冣偓灞肩瑝閺勵垱浠径宥堢缂冩哎鈧?

**閺堫亝澧界悰?*閿涙艾鍙忛柈銊︽暭閸斻劋绮涢張顏囩箥鐞涘被鈧?

#### 缂冩岸銆嶉弨閫涜礋閳ユ粍瀣佹稉宥呭煂濮濓絽顨涢崝鎵佲偓婵撶礉楠炶埖濮妯哄斧閺堝顒滄總鏍уС閿?026-11-28閿?

**闂傤噣顣?*閿涙矮绗傛稉鈧悧鍫熷Ω缂冩岸銆嶉惄瀛樺复鐠佸彞璐?`0.0`閵嗗倽绻栧☉鍫ユ珟娴滃棜鍤滈弶鈧崝銊︽簚閿涘奔绲炬稊鐔枫亼閸樿绨￠垾婊冩▕鐞涘奔璐?vs 婵傚€燁攽娑撹　鈧繄娈戦崠鍝勫瀻鎼达腹鈧柡鈧梹鎸掓晶娆忔嫲楠炴彃鍣ｇ悰宀勨敀閹峰灝鍩岄惃鍕殯閸斿崬鐣崗銊ょ閺嶆灚鈧?

**閺€瑙勭《**閿涙氨缍掓い閫涚箽閻ｆ瑤璐?0閿涘本鏌婃晶鐐扮娑擃亙绗屾稊瀣╃鞍鐞涖儳娈?*濮濓絽鈧厧顨涢崝?*閿涘苯鎮撻弮鑸靛Ω閸樼喐婀佸锝咁殯閸旇鲸鍨氶崐宥嗗М妤傛ǜ鈧?

1. `REFERENCE_REWARD` 閺傛澘顤?`clean_step = 1.0`閿涙艾鎮撻弮鑸靛姬鐡掓枼鈧粍婀幘鐐差暰 + 閸︽澘鑸扮€瑰鍙?+ 閺堟繂鎮滃锝呯埗 + 闂堢偠绀嬮柅鐔峰閳ユ繃妞傞崣鎴炴杹閵嗗倸妯婄悰灞艰礋娑撳秵妲哥悮顐ｅ⒏閸掑棴绱濋懓灞炬Ц閹峰じ绗夐崚鎷岀箹娴犺棄顨涢崝渚库偓?
2. 閸樼喐婀佸锝咁殯閸旇京绮烘稉鈧紙璇测偓宥忕窗
   - `checkpoint_numerator` 8700 閳?17400閿涘牆宕熼梻?400 閳?**800**閿?
   - `lap` 800 閳?**1600**
   - `finish` 12000 閳?**24000**
3. `REWARD_STEP_OFFSET` 娣囨繃瀵?2.0閵嗗倷绨弰顖ょ窗
   - 楠炴彃鍣ｅ?= `2 + 1 = 3`
   - 閹剧偛顣?閼藉婀村?= `2`
   - 娑撱倛鈧懘鍏橀弰顖涱劀閿涘奔绲惧顔跨獩 50%
4. `reward.py` 閸︺劍鎸掓晶娆愵梾濞村绠ｉ崥搴ゎ吀缁?`clean_step`閿涘苯鑻熼崘娆忓弳 `info["clean_step"]` 娓氬じ绨弮銉ョ箶閺嶅憡鐓￠妴?
5. 濞村鐦弬鏉款杻娑撱倖娼稉宥呭綁瀵骏绱?
   - `REFERENCE_REWARD` 娑擃厺绗夊妤€鍤悳鎷岀閸婄》绱?
   - `lap > 430 鑴?(offset + clean_step)`閿涘矂妲诲鈶┾偓婊咃紙闊厼绱￠獮鎻掑櫍閸﹀牃鈧繆鍎ㄦ潻鍥ｂ偓婊冩彥闁喕鍓伴崷鍫氣偓婵勨偓?

**閻滄澘婀惃鍕櫤缁?*

| 娴滃娆?| 閺佹澘鈧?|
|---|---|
| 濮ｅ繑顒炵€涙ɑ妞?| +2.0 |
| 楠炴彃鍣ｆ稉鈧?| 妫版繂顦?+1.0 |
| 鏉╁洣绔存稉顏堟， | +800 |
| 鏉╁洣绔撮崷?| +1600 |
| 鐎瑰矁绂?| +24000 |
| 閹剧偛顣?/ 閼藉婀?/ 閸婃帟婧?/ 閺冨爼妫?| 0閿涘牅绗夐幍锝忕礉娑旂喐瀣佹稉宥呭煂 clean_step閿?|

閺佹潙鐪獮鎻掑櫍濮濄儲鏁归惄濠佺瑐闂?`430 鑴?3 = 1290`閿涘奔绮涙潻婊€缍嗘禍搴″礋閸﹀牆顨涢崝?1600 娑撳骸鐣挧?24000閵?

**閺堫亝澧界悰?*閿涙岸鍘ょ純顔荤瑢濞村鐦鍙夋暭閿涘奔绲鹃弮鐘冲⒔鐞涘苯鍙嗛崣锝夌崣鐠囦降鈧?

#### 缂冩岸銆嶅〒鍛存祩閺嶇顕敍?026-11-28閿?

**閺嶇顕紒鎾诡啈**閿涙瓪REFERENCE_REWARD` 闁?`wall` / `time` 瀹歌尙绮￠弰?`0.0`閿涘奔绲?`REWARD_WEIGHTS` 闁插矁绻曢悾娆戞絻鐠愮喎鈧》绱濋崗鏈佃厬 **`repeat_action = -0.5` 閸?reference 濡€崇础娑撳鍙庨弽椋庢晸閺?*閳ユ柡鈧柨鐣犻崷?`fixed_mgba_env.step()` 闁插矁顫﹂惄瀛樺复閸旂姴鍩?reward閿涘奔绗夌紒蹇氱箖婵傛牕濮冲Ο鈥崇础閸掑棙鏁妴鍌濈箹閺勵垰鏁稉鈧潻妯烘躬閹碉絽鍨庨惃鍕€嶉妴?

**閺€鐟板З**閿涙瓪REWARD_WEIGHTS` 閸忋劑鍎寸拹鐔封偓鐓庣秺闂嗚翰鈧?

| 闁?| 閺?| 閺?|
|---|---|---|
| `wall` | -2.0 | 0.0 |
| `terrain` | -0.25 | 0.0 |
| `time` | -0.25 | 0.0 |
| `backwards` | -25.0 | 0.0 |
| `backtrack` | -1.0 | 0.0 |
| `low_speed` | -0.2 | 0.0 |
| `repeat_action` | -0.5 | 0.0 |
| `no_progress` | -10.0 | 0.0 |
| `stuck` | -2.0 | 0.0 |

`test_reward_steps_are_non_negative` 閺傛澘顤冮弬顓♀枅閿涙瓪REWARD_WEIGHTS` 娑撳秴绶遍崥顐ョ閸婄》绱濋梼鍙夘剾閸掑洤娲?custom 濡€崇础閺冨爼娼ゆ妯讳划婢跺秷鍤滈弶鈧崝銊︽簚閵?

**閸擃垯缍旈悽?*閿涙瓪repeat_action` 瑜版帡娴傞崥搴礉閳ユ粏绻涚紒顓炴倱閺傜懓鎮滄潪顒€鎮滈垾婵呯瑝閸愬秴褰堥幆鈺冪稈閿涘苯褰ч崜鈺€绗呴崝銊ょ稊閹衡晝鐖滈惃鍕€栭梽鎰煑閿涘牊娓舵径姘崇箾缂?3 濞嗏槄绱氶妴?

#### 闁棜顢戝Λ鈧弻銉﹀絹閸撳秴鍩岄崺铏瑰殠娑斿澧犻敍?026-11-28閿?

**闂傤噣顣?*閿涙艾甯弶銉┾偓鍡氼攽濡偓閺屻儲鏂侀崷?`if not self.seen_active:` 娑斿鎮楅敍宀冣偓宀冩崳鐠烘垵澧?`lap=2005` 鐠?progress 娑?`None`閿涘矂鍋呮稉鈧崚鍡樻暜閻╁瓨甯?`return`閿涘奔绨弰顖氫粻閸︺劏鎹ｇ捄鎴犲殠閸撳秹娼伴張婵嗗冀閻ㄥ嫯婧呮导姘帥閹峰灝鍩屾稉鈧▎?`race_started`閿涘本顥呴弻銉︽珓娑撯偓濮濄儲澧犻悽鐔告櫏閵?

**閺€鐟板З**閿涙瓪_update_reference` 閻ㄥ嫭澧界悰宀勩€庢惔蹇旀暭娑撶尨绱?

1. `ended` 閺冣晠鈧偓
2. `previous is None` 閳?baseline
3. 婢舵牠鍎撮柌宥囩枂閿涘潛eneration / frame 閸婃帡鈧偓 / track / time 閸婃帡鈧偓閿?
4. 閸氬奔绔寸敮?
5. 濮濓絽绱＄€瑰矁绂?/ abort
6. `race_state` 閺堝鏅ユ稉?`time` 閸撳秷绻橀敍鍫濇儊閸?`not_racing_or_timer_stopped`閿?
7. **闁棜顢戝Λ鈧弻銉礄閸欘亞婀?`isGoingBackwards > 15`閿?* 閳?閹绘劕澧犻崚鐗堫劃婢?
8. `progress is None` 娑撳酣顩诲▎鈥崇唨缁惧灝缂撶粩?
9. 閸忔湹缍戞總鏍уС鐠侊紕鐣?

**閺冦儱绻?*閿涙瓍PO 闁劖顒為弮銉ョ箶閺傛澘顤?`isGoingBackwards` 娑?`backwards_streak`閿涘苯鈧厧褰囬懛?`info`閿涘苯宓嗘總鏍уС閸戣姤鏆熺€圭偤妾惇瀣煂閻ㄥ嫬鈧》绱遍崣锕€濮?`clean_step`閵?

**閺傛澘顤冨ù瀣槸** `test_backwards_before_baseline`閿?

- `lap=2005`閵嗕梗time` 閸撳秷绻橀妴涔sGoingBackwards=16`閵嗕梗speed=300` 閳?閺堫剚顒?`terminated=True`閵嗕梗reason="backwards_terminated"`閵嗕礁顨涢崝杈╃搼娴?offset閵?
- 閸氬本娼禒鑸垫暭娑?`isGoingBackwards=8`閵嗕梗speed=-240` 閳?娑撳秶绮撳顫礉`backwards_streak=0`閿涘牐铔?`not_racing_or_timer_stopped`閿涘苯娲滄稉?prestart 閺冪姾绻樻惔锔肩礆閵?
- 瀹告彃缂撶粩瀣槷鐠ф稓娈戦崥灞肩鐎佃鍎忛崘浣冾攽娑撹桨绔撮懛娣偓?

**閺堫亝澧界悰?*閿涙碍婀伴悳顖氼暔娴犲秵妫ら幍褑顢戦崗銉ュ經閵?

#### 闁棜顢戝蹇撳灲娑撳簶鈧粌褰ф导姘闁啿鈧繀鎱ㄦ径宥忕礄2026-11-28閿?

**娑撯偓閵嗕浇鎹ｇ捄鎴濆闁棜顢戦崚銈呯暰**

妞ゅ搫绨鑼病閺勵垽绱伴弮鈺呪偓鈧?閳?baseline 閳?婢舵牠鍎撮柌宥囩枂 閳?閸氬苯鎶?閳?鐎瑰矁绂?abort 閳?濮ｆ棁绂岄悩鑸碘偓浣风瑢鐠佲剝妞傞崜宥堢箻 閳?**闁棜顢戝Λ鈧弻?* 閳?鏉╂稑瀹虫稉搴＄唨缁捐￥鈧倿鈧棜顢戝Λ鈧弻銉у箛閸︺劏顩惄?`lap=2005` 娑撳酣顩诲▎陇顕伴崚?`lap=0` 閻ㄥ嫬鍠呯粵鏍劄閿涘畭backwards_streak` 閸欘亜婀銈咁槱缁鳖垰濮炴稉鈧▎掳鈧?

閺傛澘顤冪拋鏉跨秿閿?

1. 閳ユ粏顓搁弮璺轰粻濮濃懇鈧繀绮涚拋?`not_racing_or_timer_stopped`閵?
2. **閳ユ粍鐦挧娑樺嚒鏉╂劘顢戞担鍡曠矝閸︺劎鐡戠挧鐤獓缁惧簱鈧繃鏁肩拋?`waiting_for_start_line`**閿涘奔绗夐崘宥勭瑢閸撳秷鈧懏璐╁ǎ鍡愨偓?
3. 閸ュ搫鐣剧敮褏骞嗘晶鍐畱 20 濮濄儱鍘规惔鏇熸暭閸?`backwards_decision_budget`閿涘苯鑻熼崝?`fallback_truncation=True`閿涘奔绗屾總鏍уС鐏炲倻娈?`backwards_terminated` 閸栧搫鍨庨妴?

**娴滃被鈧礁褰囧☉鍫熸￥鏉╂稑瀹冲妤€鍨庨弶銉︾爱**

1. `REWARD_STEP_OFFSET` 2.0 閳?**0.0**閿涙碍鐥呴張澶嬪腹鏉╂稓娈戞稉鈧銉ョ繁 0 閸掑棎鈧?
2. `REFERENCE_REWARD["clean_step"]` 1.0 閳?**0.0**閿涙埃鈧粍婀幘鐐差暰 + 閺堟繂鎮滃锝呯埗 + 闁喎瀹抽棃鐐剁閳ユ繂婀?cp=0 閻栴剝顢戦弮鏈电瘍閹存劗鐝涢敍灞肩瑝閼虫垝缍旀稉鍝勭繁閸掑棙娼靛┃鎰┾偓鍌欑箽閻ｆ瑩鏁崥宥勪簰娓氬灝鎮楃紒顓炵磻閸忕偨鈧?
3. `REWARD_WEIGHTS["speed"]` 1.0 閳?**0.0**閿涙岸鈧喎瀹冲锝咁殯閸斿崬鎮撻弽宄板讲鐞氼偆娲跨痪璺ㄥ焽鐞涘本瀵旂紒顓㈩暙閸欐牓鈧?
4. 閺傛澘顤?`REFERENCE_REWARD["no_progress_seconds"] = 20.0`閿涙eference 濡€崇础閹恒儱鍙嗛梹鎸庢埂閺冪姵鏌婃潻娑樺閹搭亝鏌囬妴?
   - 閹稿膩閹风喎鎶氬顔剧柈鐠佲槄绱濇稉宥嗗瘻閸愬磭鐡ラ弫甯礄0.2 s 娑?0.8 s 娑撳秶鐡戦梹鍖＄礆閵?
   - 濮ｅ繑顐肩搾鍛扮箖閺堫剙鐪崢鍡楀蕉閺堚偓妤傛ɑ婀侀弫鍫ｇ箻鎼达箑姘ㄥ〒鍛存祩閵?
   - 鐡掑懏妞傛潻鏂挎礀 `truncated=True`閵嗕梗reason="no_progress_timeout"`閿涘本閮ㄩ悽銊у箛閺堝婀悩鑸碘偓?bootstrap閵?
5. 閺堫亜濮為崗銉⑩偓婊嗙箾缂侇厼濮為柅?N 濞嗏剝澧搁崚鍡忊偓婵呯缁崵娈戠憴鍕灟閵?

**娑撳鈧焦妫╄箛?*

PPO 娑撳氦鐦庢导浼粹偓鎰劄閺冦儱绻旈弬鏉款杻閿涙瓪isGoingBackwards`閵嗕梗backwards_streak`閵嗕梗race_state`閵嗕梗components`閿涘牆鍙忛柈銊ュ瀻闁插骏绱濋崥顐ょ矒濮濄垺顒為敍澶堚偓涔allback_truncation`閵嗕梗legal_actions`閵嗕梗free_decision`閵嗕梗model_top_action`閵?

PPO 濮ｅ繐鐪Ч鍥ㄢ偓缁樻煀婢х儑绱癭free_decisions`閵嗕梗free_accel_top`閵嗕梗free_accel_top_ratio`閵嗕梗reached_cp4`閵嗕梗first_cp4_step`閵嗕繖free_decision` 鐎规矮绠熸稉琛♀偓婊堟姜瀵搫鍩楃挧閿嬵劄娑撴柨鎮庡▔鏇炲З娴ｆ粌顦挎禍搴濈娑擃亖鈧繐绱濋崣顏呮箒鏉╂瑤绨洪崘宕囩摜閼宠棄寮介弰鐘垫埂鐎圭偤鈧瀚ㄩ妴?

**閸ユ稏鈧焦绁寸拠?*

1. `test_backwards_before_baseline` 閹碘晛鐫嶉敍姝歭ap=2005` + 閺傜懓鎮?16/24 閳?閸у洨鐝涢崡宕囩矒濮濐澁绱辨＃鏍偧 `lap=0` 閸楁娊鈧棜顢?閳?缂佸牊顒涙稉鏂剧瑝閺?`race_started`閿涙稒鏌熼崥?8 + 鐠愮喖鈧喎瀹?閳?娑撳秶绮撳顫礉reason 娑?`waiting_for_start_line`閵?
2. 閺傛澘顤?`test_reward_has_no_free_income`閿涙艾鐣ㄩ崗銊ｂ偓涔=0閵嗕線鈧喎瀹冲▔銏犲З閸︽壆鍩囩悰宀冨楠炲弶顒為敍灞剧槨濮濄儱顨涢崝杈ㄤ航娑?0閿涘苯鑻熼崷銊у 20 缁夋帗膩閹风喐妞傞梻鏉戞倵娴?`no_progress_timeout` 閹搭亝鏌囬妴?
3. 閺傛澘顤?`test_gate_credit_paid_once`閿涙岸顩诲▎陇绻?cp=4 閸欘亜婀柇锝勭缁楁柨绶遍崚鍡礉閸嬫粎鏆€娑撳骸寮芥径宥堢箻閸戝搫娼庢稉?0閵?
4. 閸樼喕娉曢崷鍫涒偓浣哥暚鐠ф稏鈧浇顕崇粙瀣缁狙佲偓涓砅O 濮掑倻宸煎В鏃€绁寸拠鏇氱箽閻ｆ瑣鈧?

**娴滄柣鈧焦婀€瑰本鍨氶敍鍫ユ付閻喎鐤勯悳顖氼暔閿?*

1. 閻劌娴愮€规埃鈧粌鍙忕粙瀣涧閸旂娀鈧啿鈧繂鐔€缁惧灝娲栭弨鎾呯礉绾喛顓荤槐顖濐吀鏉╂稑瀹虫總鏍уС娑?0閵?
2. 閸欐妾烘禍鍝勪紣妞归箖鈹掗崶鐐存杹闁俺绻?cp=4閵?
3. 娴犮儲鏌婇惄顔肩秿娴犲酣娴傜拋顓犵矊 500 / 1,000 / 5,000 濮濄儱鑻熼崑姘扁€樼€规碍鈧嗙槑娴艰埇鈧?

#### 鐠х柉绐囩痪鍨殯閸旇鲸绱￠崣鎴礄2026-11-28閿?

**闂傤噣顣?*閿涙瓪_consume_start_reward()` 閸欘亜婀?custom 閸掑棙鏁悮顐ョ殶閻㈩煉绱濇妯款吇閻?`_update_reference` 娴犲孩婀拫鍐暏鐎瑰啨鈧倽绻冪挧鐤獓缁炬寧妞?`progress` 娴?`None` 閸欐ɑ鍨?`0`閿涘矁鈧?`reference_checkpoint_reward` 閸?`progress <= best_progress` 閺冩儼绻戦崶?0閿涘本澧嶆禒?*鏉╁洨鍤庡?0 閸?*閵嗗倽绻栭弰?agent 韫囧懘銆忕€涳缚绱伴惃鍕儑娑撯偓娑擃亜濮╂担婊愮礉閸楀瓨鐥呴張澶夋崲娴ｆ洘顫惔锔衡偓?

**閺€鐟板З**

1. `REFERENCE_REWARD` 閺傛澘顤?`"start": 200.0`閿涙矮绮?prestart 鐠囩粯鏆熼崣妯硅礋閺堝鏅?`lap=0, cp=0` 閺冩湹绔村▎鈩冣偓褍褰傞弨淇扁偓鍌氱毈娴滃骸宕熼梻?800閿涘矂鍣告径宥堢箖缁炬寧妫ゅ▔鏇炲煕閸掑棎鈧?
2. `_consume_start_reward(forward, amount=None)` 閺€顖涘瘮娴肩姴鍙嗛弫鏉库偓纭风礉custom 娴犲秶鏁?`REWARD_WEIGHTS["start"]`閵?
3. `_update_reference` 閸︺劏顓哥粻妤勭箻鎼达箑顨涢崝鍙樼閸撳秵绉风拹鐟扮暊閿涘苯鑻熷〒鍛存祩 `no_progress_seconds`閿涘牐绻冪痪鍨潣娴滃海婀″锝囨畱鏉╂稑瀹虫禍瀣╂閿涘鈧?
4. 娴犲秹娓堕弬鐟版倻濮濓絽鐖堕幍宥呭絺閺€鎾呯礉`pending_start` 閸欘亜婀€涙ê婀?prestart 鐠囩粯鏆熼弮鍓佺枂娴ｅ稄绱濋惄瀛樺复娴?`lap=0` 瀵偓婵娈戦崶鐐叉値娑撳秴褰傞弨淇扁偓?

**濞村鐦?*

- `test_reward_has_no_free_income`閿涙俺绻冪痪璺儑娑撯偓濮濄儱绶?200閿涘瞼顑囨禍灞绢偧鏉╁洨鍤庡?0閿涘奔绠ｉ崥搴ｅ焽鐞涘本鐦″銉ょ矝閺?0 楠?20 缁夋帟绉撮弮韬测偓?
- `test_gate_credit_paid_once`閿涙艾鍘涘☉鍫ｅ瀭鐠х柉绐囨總鏍уС閿涘苯鍟€閸楁洜瀚宀冪槈 cp=4 閸欘亣顓告稉鈧▎掳鈧?

**濞夈劍鍓?*閿涙瓪start=200` 娑撳骸宕熼梻?800 閻ㄥ嫭鐦笟瀣Ц閹存垿鈧娈戦敍灞肩瑝閺勵垱绁撮崙鐑樻降閻ㄥ嫨鈧倽瀚㈤崣鎴犲箛缁涙牜鏆愰崣顏勫冀婢跺秴鍟跨痪澶哥瑝鐠ф媽绻欓敍宀勬娴ｅ氦顕氶崐绗衡偓?

#### 閸欏秴鎮滈幆鈺冪稈 -100 娑撳孩妞傞梻瀵哥稈 -0.01閿?026-11-28閿?

**閺€鐟板З**

1. `BACKWARDS_TERMINATION_PENALTY` 0.0 閳?**-100.0**閵嗗倹鏌熼崥鎴︽晩鐠囶垳绮撳銏℃閿涘矂娅庢禍鍡欑矒濮濄垺婀伴煬顐礉閸愬秵澧?100閵嗗倽绻栭弰顖氭暜娑撯偓鐡掑啿顧勬径褏娈戠拹鐔封偓纭风窗鐠佲斁鈧粍甯€婢剁鍤滈弶鈧垾婵囧灇娑撶儤娓堕崸蹇曠波閺嬫粣绱濋懓灞肩瑝閺勵垶鈧啴浼╅幆鈺冪稈閻ㄥ嫬鍤崣锝冣偓?
2. `REFERENCE_REWARD["time"]` 0.0 閳?**-0.01**閿涘畭time_fast` 閳?**-0.005**閵?

**妞ゅ搫鐢穱顔碱槻**閿涙碍妞傞梻瀵哥稈閸樼喐婀伴崣顏勬躬 `race_state == 115`閿涘湵ime Trial閿涘袝閸欐垯鈧倸缍嬮崜宥勬崲閸斺剝妲?Race 濡€崇础 `113`閿涘本澧嶆禒銉ㄧ箹妞ら€涚矤閺堫亞鏁撻弫鍫礉閸欘亝鏁奸弫鏉库偓鑲╃搼娴滃孩鐥呴弨骞库偓鍌氬嚒閺€閫涜礋 `race_state in ACTIVE_RACE_STATES`閿涘矁顩惄?113/115/81閵?

**濞村鐦拫鍐╂殻**

1. `test_backwards_termination` / `test_backwards_before_baseline`閿涙氨绮撳銏狀殯閸旇鲸婀￠張娑欐暭娑?`-100 + offset = -100`閵?
2. `test_reward_has_no_free_income`閿涙矮绗夐崘宥堫洣濮瑰倵鈧粍妫ゆ禒璁崇秿鐠愮喎鈧皷鈧繐绱濋弨閫涜礋閳ユ粌褰ч張澶嬫闂傛挳銆嶉崣顖欎簰娑撻缚绀嬮敍灞肩瑬婢堆傜艾 -0.1閳ユ繐绱遍悥顒冾攽濮濄儲鏌囩懛鈧?`reward <= 0`閿涘瞼鐤拋?`total` 閸?`(-5, 0]` 閸愬懌鈧?
3. `test_gate_credit_paid_once`閿涙岸鍣告径宥堢箻閸戝搫褰ч弬顓♀枅閳ユ粈绗夐崘宥嗘箒濮濓絾鏁归惄濞锯偓婵撶礉閸忎浇顔忛弸浣哥毈閺冨爼妫跨拹鐔封偓绗衡偓?

**閻滄澘婀惃鍕繁閸掑棜銆?*

| 娴滃娆?| 閸掑棙鏆?|
|---|---|
| 鏉╁洩鎹ｇ捄鎴犲殠閿涘牅绔村▎鈩冣偓褝绱?| +200 |
| 鏉╁洣绔存稉顏堟， | +800 |
| 鏉╁洣绔撮崷?| +1600 |
| 鐎瑰矁绂?| +24000 |
| 濮?50 濞撳憡鍨欓弮鍫曟？閸楁洑缍?| -0.01 |
| 閺傜懓鎮滈柨娆掝嚖缂佸牊顒?| **-100** |
| 閸忔湹绮?| 0 |

**閺堫亝澧界悰?*閿涙碍婀伴悳顖氼暔娴犲秵妫ら幍褑顢戦崗銉ュ經閵?

#### 鐠囧墽鈻兼潏鐐垼婵傛牕濮虫稉搴㈡）韫囨ぞ绔撮懛瀛樷偓褝绱?026-11-28閿?

**闂傤噣顣介敍鍫滆⒈鐏炲偊绱?*

1. 鏉?cp=4 缁斿宓嗙紒鍫燁剾閺勵垰顕惃鍕剁礄鐠囧墽鈻肩拋鎹愵吀閿涘绱濇担鍡涘亝娑撯偓濮濄儱褰ч幎?`CURRICULUM_TARGET_REWARD` 閸旂姾绻樻禍?`reward`閿?*濞屸剝婀侀崝鐘虹箻 `components`**閿涘本澧嶆禒銉﹀瘻 components 閺嶇顕弮鍓佹箙娑撳秴鍩屾潻娆戠應閸掑棎鈧?
2. 閸樼喎鈧?`20.0` 閻╃顕崡鏇㈡， 800 婢额亜鐨敍宀€鐡ラ悾銉︽￥濞夋洖灏崚鍡楃暊娑撳骸娅旀竟鑸偓?

**閺€鐟板З**

1. `CURRICULUM_TARGET_REWARD` 20.0 閳?**500.0**閵嗗倽鎻弽鍥ㄦЦ閺佹挳妯佸▓鐢垫畱閻╊喗鐖ｉ敍宀勫櫤缁狙冨絿閸楁洟妫惃鍕閸楀﹣浜掓稉濞库偓?
2. 娑撳閲滈崥搴ｎ伂閿涘潉fixed_mgba_env.py`閵嗕梗enviroment.py`閵嗕梗retro_env.py`閿涘婀潏鐐垼閸掑棙鏁柈鑺ュΩ鐠囥儱鈧厧鍟撻崗?`components["curriculum"]`閿涘苯鑻熸穱婵堟殌 `curriculum_reward`閵?
3. 閹垹顦查垾婊呯矒濮濄垺顒?component 娑斿鎷?== reward閳ユ繆绻栨稉顏冪瑝閸欐ê绱￠妴?

**閻滄澘婀潻?cp=4 闁絼绔村銉ф畱瀵版鍨?*

| 閸掑棝鍣?| 閸?|
|---|---|
| `progress`閿涘牓妫總鏍уС閿?| 800 |
| `curriculum`閿涘牐鎻弽鍥风礆 | 500 |
| 閸氬牐顓?| 1300 |

**閺堫亝澧界悰?*閿涙碍妫ら幍褑顢戦崗銉ュ經閿涘本婀潻鎰攽閵嗕繖curriculum` 閺勵垳骞嗘晶鍐ㄧ湴閸旂姷娈戦敍宀€骞囬張澶岊瀲缁炬寧绁寸拠鏇氱瑝鐟曞棛娲婇悳顖氼暔鐏炲偊绱濋棁鈧悽銊ф埂鐎圭偞妫╄箛妤佺壋鐎?`sum(components) == reward`閵?

#### 鏉烆剙鎮滈弮鍫曟毐閸戝繐宕?0.6 閳?0.3閿?026-11-28閿?

**鐎圭偞绁存笟婵囧祦**閿涘潉ppo_train` 閺冦儱绻旈敍?3 鐏炩偓 `backwards_terminated` 娑擃厼褰查崶鐐存埂閻?18 濞嗏槄绱氶敍?

- 閸撳秳绔村銉ュЗ娴ｆ粣绱癭turn_left` / `turn_right` 閸?11 濞嗏槄绱漙accelerate` 2 濞嗏槄绱漙reverse_left_turn` 2 濞喡扳偓?
- 閸撳秳绔村?`isGoingBackwards` 閸忋劑鍎存稉?**0**閿涘牊婀為崥鎴滅矝濮濓絽鐖堕敍澶堚偓?
- 閸撳秳绔村銉┾偓鐔峰閸掑棗绔?92閳?42閵?

缂佹捁顔戦敍姘瑝閺勵垱鎸掓晶娆愬ⅵ鏉烆剨绱濋弰?*娑撯偓濞?0.6 缁夋帟娴嗛崥鎴犳纯閹恒儴娴嗘潻鍥с仈**閿涘本濡告潪锕€绱戦幋鎰冀閸氭垯鈧?

**閺€鐟板З**

1. `FIXED_ACTION_DURATIONS` 閸ユ稓顫掓潪顒€鎮?0.6 閳?**0.3**閿涘潉ACCELERATE` 娴?0.8閿涘矁娴嗛崥鎴濇倵閸旂娀鈧喍绮?0.2閿涘鈧?
2. `ACTION_DURATION_RULE_VERSION` 2 閳?**3**閿涘本妫?checkpoint 閸︺劎鐢荤拋顓炴嫲鐠囧嫪鍙婇弮鏈电窗鐞氼偅瀚嗙紒婵勨偓?
3. 鐢勬殶閿涙俺娴嗛崥?`18`閿涘苯濮為柅?`48`閿涘矁娴嗛崥鎴濇倵閸旂娀鈧?`12`閵?
4. `rl_review_test.py` 閻ㄥ嫭妞傞梹璺ㄦ暏娓氬鏁兼稉杞扮矤闁板秶鐤嗛幒銊ヮ嚤閿涘奔绗夐崘宥団€栫紓鏍垳 0.6/36閵?

**閸欏苯濮╂担婊勮穿閸氬牐鐦庢导甯窗瀹稿弶瀵滈悽銊﹀煕鐟曚焦鐪伴幘銈呮礀**

閺囧墽鐓弳鍌氱杽閻?`--blend-top2` / `--blend-coeff` 娴犮儱寮锋稉澶夐嚋閸氬海顏惃?`duration_scale` 閸欏倹鏆熼敍灞藉嚒閸忋劑鍎撮崚鐘绘珟閿涘矁鐦庢导鏉挎礀閸掓壆鍑?argmax閵?

**閺堫亝澧界悰?*閿涙碍妫ら幍褑顢戦崗銉ュ經閵?

#### `BACKWARDS_TERMINATION_GRACE` 1 閳?3閿?026-11-28閿?

**娓氭繃宓?*閿?8 濞嗏€冲讲閸ョ偞鍑介惃?`backwards_terminated` 娑擃叏绱濋崜宥勭濮濄儲妲搁弲顕€鈧俺娴嗛崥鎴犳畱 11 濞喡扳偓浣糕偓鎺曟簠閸欏秵澧?2 濞嗏槄绱欓崗鏈佃厬娑撯偓濞嗭繝鈧喎瀹冲韫礋 -240閿涘绱濋懓灞藉娑撯偓濮?`isGoingBackwards` **閸忋劑鍎存稉?0**閵嗗倽顕╅弰?`isGoingBackwards` 閸︺劍鈧儴娴嗛崪灞解偓鎺曟簠閺冩湹绱伴惉顒佹鐠哄啿鍩?16/24閿涘苯宕熺敮褌绗夌搾鍏呬簰鐠囦焦妲戞潪锔炬埂閻ㄥ嫬绱戦崣宥勭啊閵?

**閺€鐟板З**

1. `BACKWARDS_TERMINATION_GRACE` 1 閳?**3**閵嗗倽绻涚紒?3 濞嗏€冲枀缁涙牭绱欑痪?1閳? 缁夋帪绱氭稉鍝勫冀閸氭垶澧犵紒鍫燁剾閿涙稑宕熺敮褎濮堥崝銊ょ瑝閸愬秷鍤у姹団偓?
2. 缂佸牊顒涢弶鈥叉閺堫剝闊╂稉宥呭綁閿涙艾褰ч惇?`isGoingBackwards > 15`閿涘奔绗夐惇瀣偓鐔峰閵?
3. `-100` 缂佸牊顒涢幆鈺冪稈娑撳秴褰夐敍灞藉涧閸︺劎婀″锝囩矒濮濄垽鍋呭銉ュ絺閺€鍙ョ濞喡扳偓?
4. 濞村鐦弨閫涜礋閹?`grace` 瀵邦亞骞嗛敍姘缂冾喚娈?`grace-1` 濮濄儱绻€妞よ鐡ㄥú璁崇瑬 `backwards_streak` 闁帒顤冮敍宀€顑?`grace` 濮濄儲澧犵紒鍫燁剾閿涙稒鏌婃晶鐐┾偓婊冨礋鐢冨冀閸氭垳绗夌紒鍫燁剾閳ユ繀绗岄垾婊勪划婢跺秵顒滈崥鎴炵闂?streak閳ユ繀琚辨笟瀣ㄢ偓?

**妫板嫭婀?*閿涙艾鈧帟婧呴崝銊ょ稊娑撳秴鍟€韫囧懎鐣鹃懛顏呮絻閿涘本娅橀柅姘虫祮閸氭垹娈戦惉顒佹閹舵牕濮╂稉宥呭晙缂佹挻娼崶鐐叉値閿涘苯娲栭崥鍫燁劄閺佹澘绨查弰搴㈡▔閸欐﹢鏆遍妴?

**娴犲秴绶熺憴锝呭枀**閿涙瓪free_accel_ratio = 1.0` 閻ㄥ嫭鐗撮崶鐘虫Ц鐠侇厾绮屾稉顓炲殤娑斿孩鐥呴張澶庣箖闂傘劍鐗遍張顒婄礉闂団偓缁涘寮介崥鎴ｅ毀濮濊崵宸奸梽宥勭瑓閺夈儱鎮楅柌宥嗙ゴ閵?

#### 鐟欏倹绁存晶鐐插閺嶅洭鍣烘潏鎾冲弳閿?026-11-28閿?

**娓氭繃宓?*閿涙氨鏁ら幋铚傛眽瀹搞儵鐛欑拠浣衡€樼拋銈忕礉閻?agent 閸氬本鐗遍惃鍕安娑擃亜濮╂担婧库偓?.3 缁夋帟娴嗛崥鎴濆讲娴犮儲顒滅敮姝岀箖瀵垬鈧倹澧嶆禒銉ュЗ娴ｆ粍甯撮崣锝嗙梾闂傤噣顣介敍宀€鎽辨０鍫濇躬**濡€崇€烽惇瀣╃瑝閸掍即鈧喎瀹抽崪宀冪箻鎼?*閿涙艾宕熺敮褏浼嗘惔锕€娴橀柌宀勬饯濮濄垹鎷?800 闁喎瀹抽崙鐘辩娑撯偓閺嶅嚖绱漙max_frames` 鏉╂ü娑幒澶夌啊鐢囨？妞ゅ搫绨妴?

**閺傛澘顤?6 缂佸瓨鐖ｉ柌?*閿涘潉config.OBSERVATION_FEATURE_NAMES`閿?

| 缂佹潙瀹?| 瑜版帊绔撮崠?|
|---|---|
| `speed` | 閺堝顑侀崣鐑解偓鐔峰 / 1200閿涘本鍩呴崚?[-1, 2] |
| `heading` | `isGoingBackwards` / 24 |
| `progress` | 闂傘劏绻樻惔?/ 87 |
| `lap` | 閸﹀牊鏆?/ 3閿涘潷restart 閻?2005 鐟欏棔璐?0閿?|
| `time` | 濞撳憡鍨欑拋鈩冩 / 18000 |
| `no_progress` | 閸嬫粍绮哥粔鎺撴殶 / 20 |

**閺€鐟板З**

1. `config.py`閿涙瓪OBSERVATION_FEATURE_NAMES`閵嗕梗OBSERVATION_FEATURE_DIM = 6`閵嗕梗SPEED_NORM`閵嗕梗TIME_NORM`閵嗕梗MAX_RACE_PROGRESS = 87`閵?
2. `observation.py`閿涙瓪observation_features(state, progress, no_progress_seconds)`閵?
3. `reward.py`閿涙瓪RewardCalculator.features(state)`閿涘瞼娲块幒銉嚢閼奉亜绻侀惃?tracker 娑撳骸浠犲鐐额吀閺冭翰鈧?
4. `ppo_agent.py`閿?
   - `PPOActorCritic` 閺傛澘顤?`feature_dim`閿涘畭shared` 缁楊兛绔寸仦鍌濈翻閸忋儱顔旀惔?= 鐟欏棜顫?+ 閸斻劋缍旈崢鍡楀蕉 + 6閵?
   - `forward` / `separate_logits` / `evaluate_actions` 閺傛澘顤?`features` 閸欏倹鏆熼妴?
   - `PPORolloutBuffer` 鐎?`features`閿涘畭tensors()` 娑撯偓楠炴儼绻戦崶鐐偓?
   - `act` / `value` / `store` 閺傛澘顤?`features`閵?
   - checkpoint 閸愭瑥鍙?`observation_feature_dim` 娑撳骸鎮曠粔甯幢鐏忓搫顕稉宥呭爱闁板秵妞傞幎銉╂晩閼板矂娼棃娆撶帛鏉╂劘顢戦妴?
5. 娑撳閲滈崥搴ｎ伂 `reset()` 鐠佸墽鐤?`last_features`閿涘畭step()` 閸愭瑥鍙?`info["features"]`閵?
6. `train_ppo.py` / `evaluate_ppo.py` 閸︺劍鐦℃稉顏勫枀缁涙牔绱?`features`閿涙稓鐢荤拋顓濈瑢鐠囧嫪鍙婇弽锟犵崣閻楃懓绶涚紒鏉戝閵?
7. `ppo_test.py` 閻ㄥ嫭妫?checkpoint 閹碘晝娣崚鍥╁閸氬本顒為崙蹇撳箵 `feature_dim`閵?

**閺傛澘顤冨ù瀣槸**

- `test_observation_features`閿涙岸鈧喎瀹抽妴浣规篂閸氭垯鈧浇绻樻惔锔衡偓涔竢estart 閸﹀牊鏆熼妴浣镐粻濠婄偛鍨庨崸鍥劀绾喚绱惍浣碘偓?
- `test_ppo_uses_features`閿涙矮绗夐崥灞剧垼闁插繗绶崗銉ょ窗閺€鐟板綁閸斻劋缍旈崚鍡楃閿涙稓绱﹂崘鎻掑隘閼宠棄鐡ㄩ崶鐐叉倱娑撯偓閸氭垿鍣洪妴?

**瑜板崬鎼?*閿涙氨缍夌紒婊堫浕鐏炲倸顔旀惔锕€褰夐崠鏍电礉**閹碘偓閺堝妫?PPO checkpoint 娑撳秴褰茬紒顓☆唲**閿涘苯绻€妞よ绮犻梿韬测偓渚盦N 閻?`QNetwork` 閺堫剚顐奸張顏呮暭閵?

#### 閹剧偛顣鹃弨閫涜礋 -5閿?026-11-28閿?

**鐠囧﹥鏌囬弫鐗堝祦**閿?6 濞?`backwards_terminated` 娑擃叏绱濋崜?3 濮濄儱鍞撮崣鎴犳晸鏉╁洦鎸掓晶娆戞畱閺?**13 濞?*閿涘苯鍢查崐濂糕偓鐔峰闂嗗棔鑵戦崷?80閳?00閿涘牅绮庢稉鈧▎?554閿涘鈧倷缍嗛柅鐔诲垱婢?閳?閹剧偛顣?閳?閹垫挻绮﹂幒澶娿仈 閳?閸欏秴鎮滅紒鍫燁剾閵?

**閺嶇懓娲?*閿涙矮璐熼垾婊冨弿濮濓絽顨涢崝鎵佲偓婵囧Ω `wall` 閸?`clean_step` 闁€燁啎閹?0 閸氬函绱濋幘鐐差暰鐎瑰苯鍙忛崗宥堝瀭閵嗗倻鐡ラ悾銉ュ涧閻儵浜鹃垾婊冨焼閸欏秴鎮滈垾婵撶礉娑撳秶鐓￠柆鎾偓婊勬寬婢ф瑤绱扮€电厧鎮滈崣宥呮倻閳ユ縿鈧?

**閺€鐟板З**

- `REFERENCE_REWARD["wall"]` 0.0 閳?**-5.0**閵嗗倹鐦￠崣鎴犳晸娑撯偓濞嗏剝鏌婇惃鍕潾閹剧偘绗傞崡鍥ㄩ儴閹?5 閸掑棴绱?*娑撳秶绮撳銏犳礀閸?*閵?
- 娣囨繄鏆€ `clean_step = 0.0`閿涙碍鏁兼稉鐑橆劀閸婇棿绱扮拋鈺佸斧閸︽壆鍩囩悰灞肩瘍瀵版鍨庨敍宀冪箽閼冲备鈧粍妫ゆ潻娑樺娑撳秴绶遍崚鍡忊偓婵嗗斧閸掓瑣鈧?
- 閺囧墽鐓弳鍌濃偓鍐 `TERMINATE_ON_WALL`閿涘苯鍑￠幘銈呮礀閵?

**闁插繒楠囬崗宕囬兇**閿涙碍鎸掓晶?-5閿涘苯寮介崥鎴犵矒濮?-100閿涘苯宕熼梻?+560閵嗗倹澧嶆禒銉⑩偓婊勬寬婢ф瑢鈧繃鐦垾婊冨冀閸氭垟鈧繆浜ゅ妤€顦块敍灞肩瑝娴兼俺顕︾€佃偐鐡ラ悾銉ゅ瘜閸斻劍鎸掓晶娆庣啊缂佹挸娲栭崥鍫氣偓鏂衡偓鏃€鎸掓晶娆愭拱閺夈儱姘ㄦ稉宥囩波閺夌喎娲栭崥鍫涒偓?

**閺傛澘顤冨ù瀣槸** `test_wall_costs_five_per_collision`閿涙岸顩诲▎鈥茬瑐閸楀洦閮?-5閿涘本瀵旂紒顓熷复鐟欙缚绗夐崘宥嗗⒏閿涘畭terminated=False`閵?

**瀹歌尙鐓￠梽鎰煑**閿涙瓪reference_wall_event` 娴犲秷顩﹀Ч?`boosting == 0` 娑撴棃鈧喎瀹?< 600閿涘奔琚遍懓鍛倱閺冭埖鍨氱粩瀣鐠佲€茶礋娑撯偓濞嗭紕顫幘鐐偓鍌炵彯闁喐鎸掓晶娆忓讲閼宠姤绱＄拋掳鈧?

#### `GRACE` 3 閳?10閿涘苯鑻熼崑婊勵剾 500 濮濄儱鎯婇悳顖ょ礄2026-11-28閿?

**閺佺増宓?*閿涙碍鎸掓晶娆愬⒏閸掑棛鏁撻弫鍫濇倵閿涘潉wall_events = 49`閿涘瞼瀹?2.5 濞?鐏炩偓閿涘绱漙backwards_terminated` 娴犲秳璐?20/21閿涘畭max_progress = 0`閿涘畭mean_steps = 23.8`閵?

**娑撱倓閲滅紒鎾诡啈**

1. **閹碉絽鍨庢稉宥嗘Ц閻″爼顣敍灞句划婢跺秵妞傞梻瀛樺閺勵垬鈧?* 16 濞嗏€冲冀閸氭垹绮撳顫厬 13 濞嗏€冲 3 濮濄儱鍞撮幘鐐差暰閵嗗倹鎸掓晶娆忔倵鏉烇缚绱伴幍鎾寸拨閿涘本濡告潪锕€銇旀潪顒€娲栫挧娑壕闂団偓鐟曚礁顦挎禍?3 娑擃亜鍠呯粵鏍电礉閼?`grace=3` 閸︺劍浠径宥呯暚閹存劕澧犵亸杈╃波閺夌喍绨￠崶鐐叉値閵?
2. **500 濮濄儰绗夌搾鍏呬簰閸掋倖鏌囩€涳缚绡勯妴?* 500 濮?= 4 濞?rollout 閺囧瓨鏌?閳?64 娑擃亝顫惔锔筋劄閵嗗倽顔勭紒鍐╂）韫?`entropy=1.055`閿涘牅绨叉稉顏勬値濞夋洖濮╂担婊勬付婢堆呭枌 `ln(5)=1.61`閿涘绱濈粵鏍殣娴犲秵甯存潻鎴濇綆閸栤偓闂呭繑婧€閵?

**閺€鐟板З**

- `BACKWARDS_TERMINATION_GRACE` 3 閳?**10**閿涘牏瀹?3閳? 缁夋帟绻涚紒顓炲冀閸氭埊绱氶妴鍌欑矝閸欘亞婀?`isGoingBackwards > 15`閿涘奔绗夐惇瀣偓鐔峰閵?
- 閹剧偛顣?-5 娣囨繄鏆€娑撳秴褰夐妴?

**娑撳绔存潪顔款唲缂佸啯鏁奸悽?5,000 濮?*閿涘矁鈧奔绗夐弰?500閵嗗倻鎮婇悽鎲嬬窗5,000 濮?閳?39 濞?rollout 閺囧瓨鏌?閳?620 娑擃亝顫惔锔筋劄閿涘本澧犻崚姘崇箻閸忋儴鍏橀惇瀣毉鐡掑濞嶉惃鍕櫤缁狙佲偓?

#### 5000 濮濄儳绮ㄩ弸婊€绗岀純鎴犵捕鐎瑰綊鍣虹拠濠冩焽閿?026-11-28閿?

**5,000 濮濄儳绮ㄩ弸?*閿涘潉ppo_grace10_5k`閿?

| 閹稿洦鐖?| 500 濮?| 5,000 濮?|
|---|---|---|
| episodes | 20 | 171 |
| `target_cp_reached` | 1 | **11** |
| `no_progress_timeout` | 1閳? | 57 |
| `backwards_terminated` | 20/21 | 102/171 |
| entropy | 1.055 楠?| 1.163 閳?**0.919** |
| `max_progress` | 4 | 4 |

entropy 娑撳妾烽妴涔=4 鏉堢偓鍨氬▎鈩冩殶娑撳﹤宕岄敍宀冾嚛閺勫孩顫惔锔锯€樼€圭偛婀幒銊х摜閻ｃ儯鈧?

**娴ｅ棛鈥樼€规碍鈧呯摜閻ｃ儰绮?100% 閸旂娀鈧喆鈧?*

**閺嶇懓娲滈敍姘棘閺佷即鍣烘稉搴㈢壉閺堫剟鍣洪柨娆撳帳**

```
Conv(1閳?2,8,4)  160鑴?40 閳?39鑴?9鑴?2
Conv(32閳?4,4,2)         閳?18鑴?8鑴?4
Conv(64閳?4,3,1)         閳?16鑴?6鑴?4
Flatten                 閳?26,624
Linear(26624+18+6 閳?512) 閳?13.6M 閸欏倹鏆?
```

**1360 娑撳洤寮弫甯礉5000 娑?transition閵?* 閸︺劏绻栨稉顏呯槷娓氬绗呯純鎴犵捕閸欘亣鍏橀幏鐔锋値娑撯偓娑擃亙绗岄悩鑸碘偓浣规￥閸忓磭娈戦崝銊ょ稊閸嬪繒鐤嗛敍瀹巖gmax 濮樻瓕绻欐稉宥勭窗閹广垹濮╂担婧库偓鍌濈箹鐟欙綁鍣存禍鍡曡礋娴犫偓娑斿牆濮為柅鐔峰鏉堟挸鍙嗛妴浣规暭閸忣叀鐤嗘總鏍уС闁姤鐥呴張澶嬫暭閸?閳ユ粍妗堟潻婊冨闁啿鈧縿鈧?

**閺€鐟板З**

`PPOActorCritic.features` 閸?Flatten 閸撳秴濮?`AdaptiveAvgPool2d((6, 8))`閿?

- 鐏炴洖閽╃紒鏉戝 26,624 閳?**3,072**
- 妫ｆ牕鐪伴崣鍌涙殶 13.6M 閳?**缁?1.6M**閿涘牓妾?8.5 閸婂稄绱?
- 娣囨繄鏆€缁鐭戞惔锔锯敄闂傛潙绔风仦鈧?

**瑜板崬鎼?*閿涙碍澧嶉張澶嬫＋ checkpoint 娑撳秴褰查崝鐘烘祰閿涘牆鏄傜€靛憡鐗庢灞肩窗閹躲儵鏁婇敍澶涚礉韫囧懘銆忔禒搴ㄦ祩閵?

**閺堫亝鏁?*閿涙QN 閻?`QNetwork` 閺勵垰鎮撻弽椋庢畱缂佹挻鐎敍灞界摠閸︺劌鎮撻弽鐑芥６妫版﹫绱濆鍛€樼拋銈呮倵閸愬秵鏁奸妴?

**閸氱偛鎮欓梽鎰煑**閿涙瓪loop_hz 閳?1.05`閿涘苯宓嗗В蹇撳枀缁涙牜瀹?1 缁夋帇鈧?0,000 濮濄儳瀹抽棁鈧?8 鐏忓繑妞傞妴鍌欏瘜閸ョ姵妲稿В蹇旑劄闁€燁洣 mGBA 閸愭瑤绔村?PNG 閹搭亜娴橀妴?

## 2026-12-09閿濇凡orkspace agent 娴溿倖甯撮敍姘躬缁楊兛绨╅崣鎵暩閼存垵顦查敓?v8 閿?Stage 4 Combined

**閻樿埖鈧緤绱板鍙夋拱閺堢儤澧界悰宀嬬礄閺囧じ鍞挧椋庡仯閿涘鎷?* 閺堫剝鐤嗘禍銈勭帛閿?Windows/mGBA 閻ㄥ嫪琚辩紒鍕帳鐎电懓娲栭弨鎾呯礉閸忓崬娲撶仦鈧敍姘ｆ喖 閸氬奔绔寸挧椋庡仯閻ㄥ嫭顒滅敮闀愮瑏閸﹀牞绱濋敓?閸氬奔绔撮懛顏勫З閹垫澘濮╁鍫滅伐閵嗗倹鐦＄紒鍕厴閿?v8 閿?Combined閵嗗倸甯張鍝勫綀閹貉嗘崳閻愮懓鐡ㄥ锝勭瑢闁劕鐪弮銉ョ箶娑撳秴褰插妤嬬礉閺堫剚婧€娴ｈ法鏁ら張顒€婀?`mgba_start.state`閿涘湯HA-256 `a1d532bb88a45db71981f751734fa6823b575262fb7ce2a2ab34b25f279ec5db`閿涘缍旀稉鐑樻禌娴狅綀鎹ｉ悙鐧哥礉缂佹捁顔戦梽鎰暰娑撶儤婀伴張鍝勬倱鐠ч鍋ｇ€佃鐦妴鍌濈槈閹诡喗鐗撮惄顔肩秿閿涙瓪E:\exchange-epfl\Machine_Learning\cross_pc_repro\Project2\SupervisedLearning\log\cross_pc\20261209_181656`閿?

### 1. 閻劌鎽㈡禒鎴掑敩閻降鈧礁鎽㈡稉銈勯嚋濡€崇€?

- 鐠囧嫪鍙婇崗銉ュ經閿?`Project2/SupervisedLearning/baseline_eval.py`閵嗗倷濞囬悽銊х矋閸愬懍绮ㄩ敓?`post-train` 閸掑棙鏁惃鍕祼鐎规碍褰侀敓?`0e96bf8e33749433b88550903620fd87976540dd`閵嗗倸缍嬮崜宥夈€嶉惄顔碱洤缂傞缚顕氶崗銉ュ經閿涘苯褰熷铏瑰缁斿顥呴崙铏规窗瑜版洩绱濇禒搴℃祼鐎规碍褰佹禍銈堢箥鐞涘被鈧倷绻氶悾娆忓斧瀹搞儰缍旈崠铏规畱缁楁棁顔囬妴浣哥摠濡楋絽鎷?v8閵嗗倸鍑￠敓?`drive.py` 闁倸鎮庣憴鍌滄箙妞归箖鈹掗敍娑㈠帳鐎电鐦庨崚鍡曞▏閻劋绗傛潻鎷岀槑娴兼澘鍙嗛崣锝忔嫹?
- 閸︺劎瀚粩瀣梾閸戣櫣娈?`Project2/SupervisedLearning/` 娑擃叀绻嶉敓?`python baseline_eval.py --help`閿涘苯鑻熼敓?`Get-FileHash -Algorithm SHA256 .\checkpoints\bc_model_v8.pt, .\checkpoints\bc_stage4_combined.pt` 閺嶇顕稉瀣€冮妴鍌氼洤濡偓閸戠儤鏋冩禒鏈佃礋 LFS 閹稿洭鎷￠幋鏍ㄧ墡妤犲奔绗夌粭锔肩礉閸忓牆褰囧妤€鐤勯梽鍛綀闁插稄鎷?
- [閸ュ搫鐣鹃幓鎰唉](https://github.com/epfl-thl2/MLproject2026-FSD-Full-Self-Drifting/tree/0e96bf8e33749433b88550903620fd87976540dd) 璺?[Stage 4 閺堚偓缂佸牊濮ら崨濂?https://github.com/epfl-thl2/MLproject2026-FSD-Full-Self-Drifting/blob/0e96bf8e33749433b88550903620fd87976540dd/Project2/SupervisedLearning/stage4/FINAL_REPORT.md) 璺?[闁板秴顕崣锝呯窞鐎广倧鎷烽敓绲?https://github.com/epfl-thl2/MLproject2026-FSD-Full-Self-Drifting/blob/0e96bf8e33749433b88550903620fd87976540dd/Project2/SupervisedLearning/stage4/COMPARABILITY_AUDIT.md)

| 濡€崇€?| 閺傚洣娆㈤敓?| SHA-256 |
|---|---|---|
| 閸╄櫣鍤?| `bc_model_v8.pt` | `ed4c825717eb4d4d89a6475abe4d0dfc28a392e8d4e850255db68ebda114726d` |
| 缁剧姴浜搁崐娆欐嫹?| `bc_stage4_combined.pt` | `20fd665ab1966ba9f6b1667c08c6b8eeca7e09493b05c6e820661bc44e9f3fc2` |

**缂佸嫬鎲抽幎銉ユ啞閿涘奔绮庢笟娑橆嚠閻撗嶆嫹?* 閻╃鎮?20 娑擃亝妫ら幍鏉垮З鐠ч鍋ｉ敍灞艰⒈濡€崇€烽敓?20/20 濮濓絽绱＄€瑰矁绂岄敍宀€鏁ら弮鏈佃厬娴ｅ秵鏆熼崚鍡楀焼閿?235.5 缁夋帒鎷?158.1 缁夋帪绱滳ombined 閿?19 娑擃亣鎹ｉ悙瑙勬纯韫囶偓绱濇稉銈堚偓鍛倳濞嗏€虫綆閺勫墽銇氶敓?8閵嗗倸鐨濈€涙ɑ绁寸拠鏇氳厬閸欏本鏌熼崸鍥у讲鐠囧嫬鍨庨敓?3 娓氬绱漹8 閹垹顦?0/3閿涘瓔ombined 閹垹顦?3/3閵嗗倸宕熼張鍝勬磽鐏炩偓閸欘亝顥呮灞惧瘹鐎规碍顢嶆笟瀣厴閸氾箓鍣搁悳甯幢娑撳秷顩﹀Ч鍌涱劀鐢宕熺仦鈧捄鎴濆毉娑撳﹨鍫稉顓濈秴閺佸府鎷?

### 2. 瀵偓鐠烘垵澧犻柨浣哥暰鐠ч鍋ｉ崪灞绢攳閿?

- **濮濓絽鐖堕敓?*閿涙熬鎷?Peach Circuit閵嗕阜ace 濡€崇础閵嗕椒绗侀崷鍫涒偓浣告祼鐎规俺鎹ｉ悙骞库偓鍌欑喘閸忓牓鍣伴悽銊х矋閸涙ê甯慨瀣劀鐢瓕鐦庢导鎵畱娑撯偓娴犲€熸崳閻愮懓鐡ㄥ锝呭挤閿?SHA-256閵嗗倽瀚㈤崣顏囧厴娴ｈ法鏁ら張顒佹簚閺嶅洤鍣€涙ɑ銆傞敍宀冾唶瑜版洖鍙鹃崫鍫濈瑖閿涘瞼绮ㄧ拋娲鐎规矮璐熼垾婊勬拱閺堝搫鎮撶挧椋庡仯鐎佃鐦垾婵撴嫹?
- **閹垫澘濮╅敓?*閿涙矮绱崗鍫熺壋閿?`test_right_a_18_f5400`閵嗗倸娴愮€规碍褰佹禍銈堝殰鐢妇娈?`evaluation_cases_stage1_4.json` 鐏忓棗鍙剧€规矮绠熸稉铏规祲鐎佃浠径宥呯摠濡楋絿娈戦敓?5400 鐢勬暈閿?`Right+A`閿涘潰ask 17閿涘绱濋幐浣虹敾 18 鐢佲偓鍌濐嚞娴犲海绮嶉崨妯哄斧婵鈧劕鐪?manifest閵嗕够ummary 閹存牗妫╄箛妤佸閿?*鐠囥儰绶ユ稉銈喣侀崹瀣倗閼奉亞绮ㄩ弸婧库偓浣哥杽闂勫懓鎹ｉ悙鐟扮摠濡楋絽寮烽崫鍫濈瑖閵嗕焦顢嶆笟瀣帳缂冾喓鈧焦鐗庨崙鍡樻瀮娴犺泛寮锋潻鎰攽閸欏倹鏆?*閵嗗倹濮ら崨濠佽厬缂佹瑥鍤敓?Combined 閹垹顦查弮鍫曟？閿?113 鐢嶇礉閸欘垯缍旈弽绋款嚠閵嗗倽瀚㈢€圭偤妾亸浣哥摠闁板秶鐤嗘稉搴濈波鎼存挾銇氭笟瀣╃瑝閸氬矉绱濇担璺ㄦ暏閸樼喕鐦庢导浼村帳缂冾噯鎷?
- 閸ュ搫鐣鹃幓鎰唉閸欘垵顫嗗鍫滅伐鐎规矮绠熼崣濠冪墡閸戝棙鏋冩禒璁圭幢閸欐甯剁挧椋庡仯閻ㄥ嫪绨╂潻娑樺煑鐎涙ɑ銆傞崪宀勨偓鎰湰閸樼喎顫愰弮銉ョ箶闂団偓閸︺劍婀伴崷鐗堝灗缂佸嫬鍞撮崣鏍х繁閵嗗倻宸遍崢鐔奉潗閺夋劖鏋￠弮璁圭礉閸忓牆鐣幋鎰劀鐢摜绮嶉敍娑欏閸斻劎绮嶆稊鐔峰讲閸︺劌鎮撴稉鈧張顒€婀寸€涙ɑ銆傞崑姘⒈濡€崇€烽柊宥咁嚠閿涘奔绲炬惔鏃€鐖ｇ拋棰佽礋閳ユ粍娴涙禒锝堟崳閻愬厜鈧繐绱濇穱婵堟殌缁拝鎷锋径宥囧箛閻ㄥ嫮宸辨い骞库偓鍌濆閺€褰掆偓澶婂焼娓氬绱濇惔鏂垮帥閺嶈宓侀崢鐔奉潗閺冦儱绻旂涵顔款吇鐎瑰啫鐫樻禍搴樷偓娓? 婢惰精瑙﹂敓?Combined 閹存劕濮涢垾婵撶礉楠炴儼顔囪ぐ鏇⑩偓澶夌伐娓氭繃宓侀敓?
- 鐠佹澘缍?Windows閵嗕赋ython/PyTorch閵嗕沟GBA 閻楀牊婀伴妴浣筋啎婢跺洢鈧椒鍞惍浣瑰絹娴溿們鈧浇绂岄敓?濡€崇础閵嗕礁鐡ㄥ锝呮惐鐢苯寮峰鍫滅伐/閺嶁€冲櫙閺傚洣娆㈤崫鍫濈瑖閵嗗倻绮烘稉鈧憴锝囩垳閿?.3 缁夋帟娴嗛崥鎴︽閸掕翰鈧焦藟閹恒儳顏崣锝呮嫲缂佸牊顒?鐠囧嫬鍨庨柊宥囩枂閵嗗倷濞囬悽銊┿€嶉惄顔煎嚒閺堝褰查敓?ROM 閿?mGBA閿涙稒鐦＄仦鈧柌宥嗘煀閸旂姾娴囩拠銉х矋閸氬奔绔寸€涙ɑ銆傞敍灞肩矤閻╃鎮撴潏鍦櫕瀵偓婵绱濇稉銈喣侀崹瀣€庢惔蹇氱箥鐞涘被鈧倹澹堥崝銊┾偓姘崇箖濡楀牅绶ラ懘姘拱濞夈劌鍙嗛敓?

### 3. 閹笛嗩攽閸ユ稑鐪敍鍦werShell閿?

娴犲骸娴愮€规碍褰佹禍銈囨畱 `Project2/SupervisedLearning/` 鏉╂劘顢戦妴鍌氬帥閹跺﹣绗呴棃顫⒈閺夆€崇摠濡楋綀鐭惧鍕暭閹存劗顑?2 閼哄倹鐗崇€圭偟娈戠€圭偤妾担宥囩枂閿涙稖瀚㈤張澶婂斧婵顢嶉敓?閺嶁€冲櫙閺傚洣娆㈤敍灞芥倱閺嶉攱娴涢幑銏狀嚠鎼存棁鐭惧鍕┾偓鍌溿仛娓氬濞囬敓?CUDA閿涘矁瀚㈤張顒佹簚閿?CPU閿涘奔琚卞Ο鈥崇€烽柈鐣屾暏 CPU 楠炴儼顔囪ぐ鏇樷偓鍌涚槨濞嗭繝鍣搁弬鐗堝⒔鐞涘矁绻栨稉鈧幍瑙勬娴ｈ法鏁ら弬鎵畱閹佃顐奸惄顔肩秿閿涘奔绻氶悾娆愵劃閸撳秴銇戠拹銉ф畱鐏忔繆鐦敓?

```powershell
$normalState = (Resolve-Path '濮濓絽鐖剁紒鍕杽闂勫懓鎹ｉ敓?state' -ErrorAction Stop).Path
$caseState = (Resolve-Path '閹垫澘濮╃紒鍕杽闂勫懓鎹ｉ敓?state' -ErrorAction Stop).Path
$caseFile = (Resolve-Path '.\evaluation_cases_stage1_4.json' -ErrorAction Stop).Path
$calibration = (Resolve-Path '.\evaluation_calibration.json' -ErrorAction Stop).Path
$caseId = 'test_right_a_18_f5400'
$outputRoot = Join-Path '.\log\cross_pc' (Get-Date -Format 'yyyyMMdd_HHmmss')
$shared = @('--device','cuda','--max-steer-seconds','0.3','--calibration',$calibration,'--output-root',$outputRoot)
python .\baseline_eval.py @shared --checkpoint .\checkpoints\bc_model_v8.pt --state $normalState --run-id normal_v8
python .\baseline_eval.py @shared --checkpoint .\checkpoints\bc_stage4_combined.pt --state $normalState --run-id normal_combined
python .\baseline_eval.py @shared --checkpoint .\checkpoints\bc_model_v8.pt --state $caseState --cases $caseFile --case-id $caseId --run-id perturb_v8
python .\baseline_eval.py @shared --checkpoint .\checkpoints\bc_stage4_combined.pt --state $caseState --cases $caseFile --case-id $caseId --run-id perturb_combined
```

闁劖娼潻鎰攽楠炶埖顥呴弻銉ㄧ翻閸戞亽鈧繅indows 閹稿鍙嗛崣锝嗗絹缁€鍝勫鏉炶姤婀板▎锛勬晸閹存劗娈?mGBA Lua 濡椼儲甯撮敍宀嬫嫹鐠併倖膩閹风喎娅掗崷銊ㄧ箥鐞涘被鈧礁褰叉禒銉ょ矤閹稿洤鐣剧€涙ɑ銆傛径宥勭秴閿涙稖瀚㈠鍫滅伐 JSON 閼奉亜鐢?`state_path`閿涘苯鍙嗛崣锝勭窗娴兼ê鍘涙担璺ㄦ暏鐎瑰喛绱濇い缁樼壋閿?*閺堚偓缂佸牐绻嶉敓?manifest 閻ㄥ嫬鐡ㄥ锝呮惐閿?*閵嗗倹藟閹恒儰鑵戦弬顓熷灗婢跺秳缍呮径杈Е閺冭绱濇穱婵堟殌闁挎瑨顕ら弮銉ョ箶閿涘奔鎱ㄦ径宥呮倵娴犮儲鏌?run ID 闁插秷绐囬崣妤€濂栭崫宥呯湰閿?

### 4. 婵″倷缍嶆灞炬暪閸滃苯娲栭敓?

- **濮濓絽鐖舵す楣冣敀**閿涙矮绻氱€涙ɑ鐦＄仦鈧?summary閵嗕椒绨ㄦ禒鑸垫）韫囨鎷扮紒鎾剁暬閻㈠娼伴敍娑滎唶瑜版洘顒滃蹇撶暚鐠ф稐淇婇崣鏋偓浣圭埗閹村繐鍞撮悽銊︽閵嗕礁甯慨瀣倳濞嗗府鎷烽敓鑺ュ床缁犳鎮曞▎鈥虫嫲 HUD/缂佹挾鐣婚崥宥嗩偧閵嗗倸鐨?`lap=3` 娑撳孩顒滃蹇曠波缁犳鍨庡鈧拋鏉跨秿閵嗗倽绻冮崢璁虫眽瀹搞儳婀呴崚鎵畱缁楊兛绨查崥宥勭瑢閹躲儱鎲￠惃鍕儑閸忣偄鎮曢崸鍥付閻劍婀板▎锛勬暰闂堛垺鐗崇€电櫢绱遍懟銉嚢閺侀绗夋稉鈧懛杈剧礉閸氬本妞傛穱婵堟殌娑撱倗顫掔拠缁樻殶閵嗗倹鐖堕幋蹇氼吀閺冭泛鎷扮粙瀣碍婢ф瑩鎸撻弮鍫曟？閸掑棗鍨敓?
- **缁剧姴浜?*閿涙俺顔囪ぐ鏇燁攳閿?ID閵嗕浇顕敓?鐎圭偤妾▔銊ュ弳鐢佲偓浣哥杽闂勫懏瀵旂紒顓炴姎閺佽埇鈧線鍣撮弨鎯ф姎閵嗕焦妲搁崥锕€褰茬拠鍕瀻閵嗕焦浠径宥呭灲鐎规矮绗岄幁銏狀槻閼版妞傞敍鍫濇姎閿涘鈧椒绗呮稉鈧柆鎾绘，閸滃本娓剁紒鍫濈暚鐠ф稏鈧倹閮ㄩ悽銊ュ斧濡楀牅绶ラ惃鍕灲鐎规氨鐛ラ崣锝冣偓浣告勾瑜般垹寮锋潻鍥，鐟欏嫬鍨妴鍌欑箽閻ｆ瑤绮犲▔銊ュ弳閸撳秴鍩岄幁銏狀槻/鐡掑懏妞傞惃鍕焻閸ョ偓鍨ㄩ悧鍥唽閵嗗倹婀憴锕€褰傞妴浣稿嚒鐟欙箑褰傛担鍡曠瑝閸欘垵鐦庨崚鍡愨偓浣稿讲鐠囧嫬鍨庢径杈Е閵嗕焦鍨氶崝鐔峰瀻閸掝偉顔囪ぐ鏇幢閺堚偓缂佸牆鐣挧娑楃瑝閼宠姤娴涙禒锝嗕划婢跺秵鍨氶崝鐕傛嫹?
- **娴溿倓绮?*閿涙艾婀張顒冨Ν鐞涖劌鍞存繅顐㈡磽鐞涘本婀伴張铏圭波閺嬫粣绱濋柧鐐复閸掔増鐦＄仦鈧?manifest閵嗕够ummary閵嗕椒绨ㄦ禒鑸垫）韫囨ぞ绗岄幋顏勬禈閹碘偓閸︺劎娲拌ぐ鏇幢閸欙箒顔囬幍褑顢戦弮銉︽埂閵嗕浇顔曟径鍥モ偓浣哥杽闂勫懎鎳℃禒銈冣偓浣哥摠濡楋絾妲搁崥锔跨瑢閸樼喐婧€閸氬苯鎼辩敮灞藉挤娴犺缍嶉柊宥囩枂瀹割喖绱撻妴鍌欒⒈濡€崇€风挧椋庡仯娑撳秴鎮撻幋鏍у涧閺堝绔撮弬鐟板讲鐠囧嫬鍨庨弮璁圭礉鐠囥儳绮嶅В鏃囩窛鐠侀璐熼垾婊勬￥濞夋洖鍨界€规埃鈧縿鈧倽瀚㈤崣灞炬煙閸у洤褰茬拠鍕瀻閼板瞼绮ㄩ弸婊€绗夐崥灞肩艾閸樼喐濮ら崨濠忕礉婵夘偄鍟撻垾婊勬弓婢跺秶骞囬垾婵嗗挤娑撱倖婧€妫ｆ牗顐奸崣顖ゆ嫹鐠併倗娈戝顔肩磽閿涘奔绗夌粵娑欏竴婢惰精瑙﹂柌宥堢槸閿?

| 閺堫剚婧€鏉╂劘顢?| 鐎涙ɑ銆傞崫鍫濈瑖 / 濡楀牅绶?| 濮濓絽绱＄€瑰矁绂?/ 濞撳憡鍨欓悽銊︽ | 缂佹挾鐣婚崥宥嗩偧 / 闁儲绁撮崥宥嗩偧 | 濞夈劌鍙嗛妴浣稿讲鐠囧嫬鍨庨妴浣逛划婢跺秶绮ㄩ弸婊冨挤鐢勬殶 | 鐠囦焦宓侀惄顔肩秿 |
|---|---|---|---|---|---|
| 濮濓絽鐖?璺?v8 | `a1d532bb閳ヮ泲c5db`閿涘牊婀伴崷鐗堟禌娴狅綇绱?| 閿?/ 282.1 s | 8 / 7 | 閺冪姵澹堥敓?| `log\cross_pc\20261209_181656\normal_v8` |
| 濮濓絽鐖?璺?Combined | `a1d532bb閳ヮ泲c5db`閿涘牊婀伴崷鐗堟禌娴狅綇绱?| 閿?/ 114.8 s | 8 / 7 | 閺冪姵澹堥敓?| `log\cross_pc\20261209_181656\normal_combined` |
| 閹垫澘濮?璺?v8 | `a1d532bb閳ヮ泲c5db` / `test_right_a_18_f5400` | 閿?/ 158.8 s | 8 / 7 | 瀹歌尪袝閸欐垯鈧礁褰茬拠鍕瀻閵嗕焦浠径宥嗗灇閿?360 閿?| `log\cross_pc\20261209_181656\perturb_v8` |
| 閹垫澘濮?璺?Combined | `a1d532bb閳ヮ泲c5db` / `test_right_a_18_f5400` | 閿?/ 116.0 s | 8 / 7 | 瀹歌尪袝閸欐垯鈧礁褰茬拠鍕瀻閵嗕焦浠径宥嗗灇閿?161 閿?| `log\cross_pc\20261209_181656\perturb_combined` |

**閺堫剚婧€缂佹捁顔戦敍鍫濆嚒閹笛嗩攽閿?*閿涙矮琚卞Ο鈥崇€烽崷銊︽拱閸︾増娴涙禒锝堟崳閻愮懓娼庡锝呯础鐎瑰矁绂岄敍灞芥倳濞嗏€虫綆娑撹櫣顑?8閿涘瓔ombined 濮濓絽鐖堕悽銊︽閺囧鐓敓?14.8 s vs 282.1 s閿涘鈧倹瀵氱€规碍澹堥敓?`test_right_a_18_f5400` 娑撳寮婚弬鐟版綆閸欘垵鐦庨崚鍡曠瑬闁姤浠径宥嗗灇閸旂噦绱檝8 360 鐢佲偓涓唎mbined 161 鐢嶇礆閿涘苯娲滈敓?*閺堫亜顦查敓?*閸樼喐濮ら崨濞锯偓娓? 婢惰精瑙﹂妴涓唎mbined 閹存劕濮涢垾婵撶幢閸樼喎娲滈弰顖涙禌娴狅綀鎹ｉ悙閫涚瑢閸樼喐婧€閹垹顦茬€涙ɑ銆傛稉宥呮倱閿涘本鏁為崗銉ㄦ儰閻愰€涚瑝閸氬被鈧倸鎮曞▎鈥茬瑢閻㈠娼版稉鈧懛娣偓鍌涙拱閺堢儤娴涙禒锝堟崳閻愰€涚瑓 Combined 娴犲秳绱敓?v8閿涘牊浠径宥嗘纯韫囶偁鈧礁鐣挧娑欐纯韫囶偓绱氶敍灞肩稻娑撳秵鐎幋鎰嚠閸樼喓绮ㄧ拋铏规畱缁拝鎷锋径宥囧箛閿涘矂娓堕崢鐔告簚閹垹顦茬€涙ɑ銆傞崥搴㈠閼充粙鐛欑拠渚婄幢瑜版挸澧犳稉宥堝喕娴犮儲宓佸銈呮儊閸愬厖绻氶敓?Combined 閿?V9 閹垹顦查崐娆撯偓澶涚礉娑旂喐婀拠浣哥杽閿?

閺堫剚婧€閻滎垰顣ㄦ稉搴℃嚒娴犮倧绱癱ommit `0e96bf8e33749433b88550903620fd87976540dd`閿涙矅indows-10-10.0.26300閿涙稓绮烘稉鈧憴锝囩垳閿?.3 s 鏉烆剙鎮滈梽鎰煑閵嗕胶顏敓?8765閿涙稒顒滅敮鍝ョ矋娑撳孩澹堥崝銊х矋閸у洨鏁ら崥灞肩 `mgba_start.state`閿涙稒顢嶆笟瀣╃瑢閺嶁€冲櫙閺夈儴鍤滈崶鍝勭暰閹绘劒姘﹂妴鍌氭嚒娴犮倓绗岄柅鎰湰 manifest/summary/events/screenshots 鐟欎焦澹掗惄顔肩秿 `log\cross_pc\20261209_181656`閿?

閸欙讣绱板鎻掔毦鐠囨洍鈧粈绗夋担璺ㄦ暏閺堫剚婧€鐎涙ɑ銆傞垾婵撶礉瑜版挸澧犻弮鐘崇《鐎瑰本鍨氶垾鏂衡偓鏂挎祼鐎规碍褰佹禍銈勭波鎼存挻婀幓鎰唉娴犺缍?`.state`/`.ss0` 閺傚洣娆㈤敍灞藉斧閺堣櫣娈戦悥鎯版崳閿?`mgba_race8_native.state`閿涘牊鍨?`mgba_start.ss0`閿涘鈧梗test_right_a_18_f5400` 鐎电懓绨查崣妤佸付鐠ч鍋ｉ敓?`eval_states_race8_manifest.json` 閸у洭娓堕崥鎴犵矋閸涙鍌ㄩ崣鏍モ偓鍌涙櫊閺堫剚婧€缂佹捁顔戞稉琛♀偓婊勬禌娴狅綀鎹ｉ悙骞库偓浣规弓婢跺秶骞囬垾婵撶幢瀵板懎褰囧妤€甯€涙ɑ銆傞崥搴㈠瘻閸氬奔绔撮崨鎴掓姢闁插秷绐囬崶娑樼湰閿涘苯鍟€娴ｆ粍娓剁紒鍫濆灲鐎规熬鎷?

## 2026-12-10???????????PreMetrics ???

?? `PreMetrics.md` ? `PredictionModel.md` ????????? + ?? ? ? 1 ??????????1 ?????? 59.7275 FPS ?? `H = 60` ??? 1.005 s??

### ????

- `SupervisedLearning/src/predictor.py`?`FramePredictor`????? U-Net???????????????`encode_mask`?`predict_1s`?checkpoint ???
- `SupervisedLearning/src/predict_dataset.py`??????????????
- `SupervisedLearning/predict_collect.py`?????????? A / A+Left / A+Right ? 60 ??????????????
- `SupervisedLearning/predict_train.py`???? L1 + ?? L1 ?????? MAE ?????
- `SupervisedLearning/predict_demo.py`??? + ?? ? ??? BMP?
- `SupervisedLearning/predict_extract.py`?????????? 1 ?????? `approx=1`??

### ?? v8 ?????????

`predict_extract.py` ? `demonstrations/` ????????????? ? [60, 70]???? 1 s?????

- ? 284 ??`run_01?12` ? `recovery_01?07`???? `demonstrations/pairs_approx`?
- ????? `held_updates` ? `approx=1`??????? t?t+60????? PreMetrics ?????

### ????sigmoid ???????

- 8 ??284 ???? MAE 23.6??? 24.0?0?255 ???????????? 18.1?
- ????????????L1 ????????????????????????????
- ????? `tmp/predictor_demo.bmp`????????? v2 ????????

### ???????? + ????

- ?? `FramePredictor`?`prediction = clamp(image_t + delta)`?`delta = (sigmoid(out) - 0.5)`????????????????? = L1 + 0.2 ? ?????? L1?
- ???? 8 ???? MAE 17.84??? 18.15????? 18.14????? ?? 32.41??? 32.41????? 32.62?
- ???????????????????????????????????????MAE ???????????????????
- ???`tmp/predictor_demo_v2.bmp`?checkpoint `checkpoints/frame_predictor.pt`??? `log/predict_train_20261210_115839.json`?

### ????????

- ????? 8 ???????`held_updates` ???? 60?70????? 60?????????????????
- ?? MAE ??????????????????????????PreMetrics ??????? V8 ????/??????????????????
- ????? `predict_collect.py` ????????? A / A+Left / A+Right ???? t?t+60 ???????????????????? PreMetrics ????/?? MAE?SSIM?V8 ????????????????????????? GAN?

## 2026-12-11閿濇粈绗呴敓?agent 閹笛嗩攽娴犺濮熼敍姘辩翱閿?60 鐢囶暕濞村绗岄悪顒傜彌濮ｆ棁绂屾灞炬暪

**閻樿埖鈧緤绱板鍛⒔鐞涘矉鎷?* 閺堫剝鐤嗙憰浣告礀缁涙柧绔存稉顏堟６妫版﹫绱扮紒娆忕暰娑撯偓瀵姴缍嬮崜宥囦紗鎼达箑娴橀崪灞肩娑擃亝瀵旂紒顓熷瘻闁款噯绱濇０鍕ゴ閸戣櫣娈戦敓?60 鐢呮暰闂堫澁绱濋懗钘夋儊濮ｆ梻娲块幒銉ヮ槻閸掕泛缍嬮崜宥囨暰闂堛垺娲块弮鈺冪舶閸戣桨绗岄惇鐔风杽閺堫亝娼甸悽濠氭桨娑撯偓閼峰娈?V8 鏉烆剙鎮滃楦款唴閿涚喍濞囬悽銊︽拱閸︽澘鍑￠張澶屾畱闁插洭娉﹂妴浣筋唲缂佸啩鍞惍浣告嫲閸愯崵绮ㄩ敓?V8閵嗗倹妫€圭偤鐛欓敓?284 缂佸嫭鐗遍張顒佹Ц鏉╂垳鎶€闁板秴顕敓?4 閺夆剝绁寸拠鏇熺壉閺堫兛绗傚Ο鈥崇€烽崗銊ユ禈 MAE 閿?18.15閿涘苯顦查崚璺虹秼閸撳秴鎶氶敓?18.14閵嗗倽绻栨稉顏呮殶鐎涙褰ф担婊勬＋鐎圭偤鐛欑拋鏉跨秿閵嗕繏閺冄嗩唲缂佸啯妫╄箛姊?../SupervisedLearning/log/predict_train_20261210_115839.json)

1. **瀵よ櫣鐝涢張顒冪枂鐎圭偤鐛欓惄顔肩秿閿?* 閿?`SupervisedLearning/` 娑撳璐熼張顒冪枂閺嶉攱婀伴妴浣规綀闁插秴鎷伴弮銉ョ箶闁瀚ㄩ弬鎷岀熅瀵板嫨鈧倽顔囪ぐ鏇氬敩閻胶澧楅張顑锯偓浣鼓侀幏鐔锋珤閻楀牊婀伴妴浣哥摠濡楋絽鎼辩敮灞烩偓涔? 閺夊啴鍣搁崫鍫濈瑖閸滃矂娈㈤張铏诡潚鐎涙劑鈧倷绻氶悾娆愭＋閿?`frame_predictor.pt`閿涙稖顔勭紒鍐╂閺勬儳绱￠幐鍥х暰閺傜増鏆熼幑顔炬窗瑜版洑绗屾潏鎾冲毉閺傚洣娆㈤妴鍌氬帥绾喛顓?mGBA 閼虫垝绮犳稉鈧禒鑺ヮ劀閸︺劑鈹氭す鍓佹畱 Peach Circuit 鐎涙ɑ銆傛径宥勭秴閿?

2. **閺嶇鐤勯獮鏈垫叏濮濓綁鍣伴梿鍡樻鎼村骏鎷?* 閺堫剙婀?`predict_collect.py` 閸掑棗绱戠拠璇插絿閹搭亜娴橀崪灞芥姎閸欏嚖绱濊ぐ鎾冲 `held_updates` 閺夈儴鍤滄稉銈嗩偧鐢冨娇閻╃鍣洪敍灞肩瑬閸氬奔绔寸€涙ɑ銆傞惃鍕倗閸斻劋缍旂悮顐㈠晸閹存劒绗夐敓?`anchor_id`閵嗗倷绱崗鍫濐槻閿?`prediction` 閸掑棙鏁鍙夋箒閻ㄥ嫮绨跨涵顕€鍣伴梿鍡標夐幒銉ょ瑢閺嶏繝鐛欓妴鍌滄暠濡剝瀚欓崳銊ユ躬鐠ч鍋ｉ崪宀€绮撻悙鐟版倗閼奉亞娈戠敮褑绔熼悾宀€绱︾€涙ɑ鍩呴崶鎯ф嫲鐢冨娇閿涘矁顔囪ぐ鏇＄箹 60 濞嗏剝娲块弬鏉跨杽闂勫懐鏁撻弫鍫㈡畱閹稿鏁妴鍌欒礋閸氬奔绔寸€涙ɑ銆傞惃鍕瀻閺€顖氬彙閿?`parent_race_id` 閿?`anchor_id`閿涘奔浜掗崝銊ょ稊閸欏﹪鍣告径宥囩椽閸欏嘲灏崚鍡氼唶瑜版洏鈧倸澧ч梽銈勮厬闁梹宕查柨顔衡偓浣芥硶婢跺秳缍呴妴浣瑰絹閸撳秴鐣挧娑栤偓浣告姎瀹割喖绱撶敮鍛婂灗缂傚搫娴橀惃鍕帳鐎电櫢绱濋獮鎯邦唶瑜版洖甯崶鐙呮嫹?

3. **閸忓牅姘︽稉鈧稉顏勫讲闁插秵鏂侀惃鍕毈閺嶅嚖鎷?* 娴犲骸鎮撴稉鈧崗銉ラ泦鐎涙ɑ銆傞崚鍡楀焼閿?`A`閵嗕梗A+Left`閵嗕梗A+Right` 閿?60 鐢嶇礉閸愬秳绮犻惄绋挎倱鐎涙ɑ銆傞柌宥咁槻娑撯偓閿?`A`閿涘矁绻栧▎鈥叉眽娑撳搫娆㈤敓?Python 鐠囪褰囬妴鍌欑箽鐎涙鎹ｉ悙鐟版禈閵嗕椒绗佸鐘垫埂鐎圭偞婀弶銉ユ禈閵嗕線鍣告径宥呭瀻閺€顖滄畱缂佸牏鍋ｉ崶鎯ф嫲鐢勬）韫囨ぜ鈧倿鈧俺绻冮弶鈥叉閿涙艾鎮囬崚鍡樻暜鐠ч鍋ｉ崶鍙ョ閼疯揪绱濆В蹇旀蒋鐠佹澘缍嶉惃鍕窗閺嶅洤鎶氶幁棰佽礋 `t+60`閿涘苯鐤勯梽鍛瘻闁款喛顩惄鏍у弿閿?60 濞嗏剝娲块弬甯礉闁插秴顦查崚鍡樻暜閻ㄥ嫮绮撻悙鐟版禈娑撯偓閼锋番鈧倸銇戠拹銉︽閸忓牆鐣炬担宥咁槻娴ｅ秲鈧焦瀵滈柨顔藉灗閹搭亜娴橀惃鍕浕娑擃亜妯婂鍌︾礉閸愬秹鍣哥捄鎴炴拱濮濄儻鎷?

4. **閹稿鏆ｉ崷鐑樼槷鐠ф稑鍨濋崚鍡礉閸愬秵澧块柌鍥锋嫹?* 瀵ら缚顔呮＃鏍枂閿?6 閸﹁櫣瀚粩瀣槷鐠ф冻绱濇０鍕帥閸掑棔璐?2 閸﹂缚顔勭紒鍐挎嫹? 閸︽椽鐛欑拠渚婃嫹? 閸︾儤绁寸拠鏇幢濮ｅ繐婧€閸忓牅浜掗敓?40 娑擃亙绗夐崥宀冩崳閻愰€涜礋闁插洭娉﹂惄顔界垼閿涘矁顩惄鏍纯闁挶鈧礁涔忓顖樷偓浣稿礁瀵垰鎷伴崑蹇氬焻閵嗗倹鐦℃稉顏囨崳閻愬湱鏁撻幋鎰瑏娑擃亜濮╂担婊冨瀻閺€顖ょ礉闁插秴顦查弽锟犵崣閸掑棙鏁崣顏囶吀娑撯偓濞嗗府鎷烽敓鍊熺翻閸戠儤鐦挧娑栤偓浣哥摠濡楋絻鈧礁鍨庨弨顖氭嫲闂嗗棗鎮庡〒鍛礋閿涘本鐗抽弻銉╁櫢婢跺秷寤烘潻閫涚瑢鐎涙ɑ銆傞敍娑樻倱娑撯偓濮ｆ棁绂岄惃鍕倗閸﹀牄鈧礁鎮撴稉鈧€涙ɑ銆傚ú鍓ф晸閻ㄥ嫬鍙忛柈銊ュ瀻閺€顖氭綆鏉╂稑鍙嗛崥灞肩闂嗗棗鎮庨妴鍌涙＋閿?`approx=1` 閺嶉攱婀伴崡鏇犲鐎涙ɑ鏂侀敓?

5. **鐠侇厾绮屾稉鈧稉顏堫暕閸忓牞鎷风€规氨娈戝Ο鈥崇€烽敓?* 閿?`predict_train.py` 閸滃瞼骞囬張澶嬬暙瀹割噣顣╁ù瀣珤閿涘本閮ㄩ悽銊ュ剼閿?L1 閿?0.2 閸婂秵顫惔锔藉疮婢舵唻绱濆楦款唴閸ュ搫鐣?seed 2026閵嗕攻atch 16閵嗕礁顒熸稊鐘靛芳 0.0002閿涘奔绗傞敓?40 epochs閵嗗偊鎷风拋銈堫唲缂佸啫娅掔拠璇插絿濮濄儵顎?4 閻ㄥ嫭鏆ｉ崷鍝勫灊閸掑棴绱遍懟銉ョ秼閸撳秵瀵滈柌鍥肠閹佃顐奸敓?`run_id` 閼奉亜濮╅幏鍡楀瀻閿涘苯鍘涢幒銉ュ弳瀹歌弓绻氱€涙娈戝В鏃囩濞撳懎宕熼妴鍌滄暏妤犲矁鐦夐梿鍡涒偓澶婄暰 checkpoint 閸氬酣鏀ｇ€规碍娼堥柌宥呮嫲闁板秶鐤嗛敍宀冾唶瑜版洖鐤勯梽鍛嚒娴犮們鈧焦娓舵担瀹犵枂濞嗏€虫嫲鐠侇厾绮岄弮銉ョ箶閿?

6. **閸︺劎鏆€閸戠儤鐦挧娑㈢崣閺€璁规嫹?* 鐎电懓鎮撴稉鈧弶鈩冪壉閺堫剨绱濋幎濠傜秼閸撳秴娴橀妴渚€顣╁ù瀣弓閺夈儱娴橀崪宀€婀＄€圭偞婀弶銉ユ禈闁礁鍙嗛崥灞肩娑擃亜鍠曢敓?V8閿涘奔浜掗張鈧崥搴濈娑擃亣绶崙杞扮稊閸欏倻鍙庨妴鍌炩偓鎰簚閸掓鍤径宥呭煑瑜版挸澧犵敮褌绗屾０鍕ゴ閸ｃ劎娈戝锕佹祮娑撯偓閼峰宸奸妴浣稿礁鏉烆兛绔撮懛瀵稿芳閵嗕礁鎮囬懛顏咁劀绾喗鏆?閹粯鏆熼妴浣圭础鏉烆剚鏆熼敍灞间簰閸欏﹤娴愮€规俺绂岄柆鎾冲隘閿?MAE閿?閿?55閿涘鈧倹鐓囬弬鐟版倻閺冪姵鐗遍張顒佹閿?N/A閵嗗倸鍟€鐎佃鐦℃稉顏囨崳閻愮櫢绱濋悽銊ユ倱娑撯偓閸栧搫鐓?MAE 鐏忓棙鐦″鐘活暕濞村娴樻稉搴濈瑏瀵姷婀＄€圭偛鍨庨弨顖氭禈閸栧綊鍘ら敍灞惧Г閸涘﹥顒滅涵顔芥殶閵嗕焦鈧粯鏆熼崪灞介挬鐏炩偓閺佸府绱遍棁鈧憰浣稿灲閺傤厽瀵滈柨顔肩敨閺夈儳娈戞晶鐐垫抄閺冭绱濇晶鐐插閸氬瞼绮ㄩ弸鍕┾偓浣告倱妫板嫮鐣婚妴浣稿涧閻娴橀惃鍕嚠閻撗佲偓鍌涚ゴ鐠囨洜绮ㄩ弸婊冨涧娴ｆ粍娓剁紒鍫ｇ槑閸掑棎鈧繏鐎瑰本鏆ｉ幐鍥ㄧ垼娑撳孩璐╁ǎ鍡欑叐闂冮潧褰涘鍒?PreMetrics.md)

7. **閸ョ偛锝炵紒鎾寸亯閿涘瞼绮ㄩ弶鐔告拱鏉烆噯鎷?* 閸︺劍婀伴懞鍌欑瑓鏉╄棄濮為幍褑顢戦弮銉︽埂閵嗕椒鍞惍浣哄閺堫兙鈧浇绻嶇悰灞芥嚒娴犮們鈧焦鏆熼幑顔煎灊閸掑棙绔婚崡鏇樷偓涔eckpoint閵嗕椒绗侀崚鍡樻暜鐎靛湱鍙庨崶淇扁偓渚€鈧劖鐗遍張顒冦€冮崣濠団偓鎰簚濮瑰洦鈧崵娈戠捄顖氱窞閵嗗倸鍨庨崚顐ヮ嚛閺勫酣顣╁ù瀣禈濮ｆ柨顦查崚璺虹秼閸撳秴鎶氭径姘灲鐎佃鍨ㄧ亸鎴濆灲鐎甸€涚啊婢舵艾鐨▎鈥充箯鏉烆剙鎷伴崣瀹犳祮閿涘奔浜掗崣濠佺瑏缁夊秵瀵滈柨顔炬畱閺堫亝娼甸懗钘夋儊鐞氼偄灏崚鍡愨偓鍌濆閸欘亜鐣幋鎰板櫚闂嗗棙鍨ㄧ紒鎾寸亯閹镐礁閽╅敍宀€鍙庣€圭偛鍟撻弰搴″嚒妤犲矁鐦夐崚鏉挎憿娑撯偓濮濄儻绱卞ù瀣槸闂嗗棔绗傞惃鍕波閺嬫粍妫ょ拋鐑橆劀鐠愮喖鍏樼憰浣风箽閻ｆ瑱鎷?

## 2026-12-12閿濇粌绱戝┃鎰波鎼存捁鐨熼惍鏃撶窗鐟欏棜顫庣拠鍡楀焼 + 鐠囶參鐓堕幘顓熷Г

**閻╊喚娈戦敓?* 鐎佃鐦崶娑楅嚋 EPFL Mario Kart 瀵偓濠ф劒绮ㄦ惔鎿勭礉閸ョ偟鐡熼崫顏冮嚋鐎瑰本鍨氭禍鍡楃暚閺佺顫嬬憴澶庣槕閸掝偂绗岀拠顓㈢叾閹绢厽濮ら敍灞借嫙鐠佹澘缍嶉崗璺虹杽閻滅増鏌熷蹇嬧偓鍌欑波鎼存挸鍘犻梾鍡楁躬 `C:\Users\43057\AppData\Local\Temp\opencode\mariorepos\`閿涘牅澶嶉弮鍓佹窗瑜版洩绱濇稉宥夋妞ゅ湱娲伴幓鎰唉閿涘鎷?

### 缂佹捁顔?

- **`mario-KaRRt`**閿涙艾娲撴稉顏冭厬閺堚偓鐎瑰本鏆ｉ敍宀€顏崚鎵伂鐎圭偟骞囬垾婊嗩潒鐟欏鐦戦敓?閿?鐟欏嫬鍨崘宕囩摜 閿?鐠囶參鐓堕幘顓熷Г閳ユ繐绱濋獮璺哄瘶閸氼偊妫撮悳顖濈槑娴煎府鎷?
- **`Squad1`**閿涙矮绡冪€圭偟骞囨禍鍡忊偓婊勫焻閿?閿?閺傜懓鎮滈崚鍡欒 閿?鐠囶參鐓堕幓鎰仛閳ユ繐绱濋柧鎹愮熅鐎瑰本鏆ｆ担鍡樐侀崹瀣嫲鐟欏嫬鍨弴瀵哥暆閸楁洩鎷?
- **`AutoMario`**閿涙瓊ES閵嗗ァuper Mario Bros閵嗗娈?A3C/A3G 瀵搫瀵茬€涳缚绡勯敍灞肩瑝閿?Mario Kart閿涘奔绡冨▽鈩冩箒鐠囶參鐓堕敓?
- **`BlindKart`**閿涙瓊64閵嗗ario Kart 64閵嗗娈?TensorKart 瀵繑膩娴犲灝顒熸稊鐙呯礉閻㈠娼?閿?閿?閿?閸欑绱濋弮鐘侯嚔闂婄鎷?

### mario-KaRRt 閻ㄥ嫬鐤勯敓?

1. **濡剝瀚欓崳銊ょ瑢闁插洭娉?*閿涙table-retro 閿?SNES閵嗗ァuper Mario Kart閵嗗绱濆Ο鈩冨珯閸ｎ煉鎷风€规碍鈧冨讲閸ョ偞鏂侀妴鍌氱秿閸掕泛褰х€涙ɑ鐦＄敮褎瀵滈柨顔衡偓涓稟M 閸欐﹢鍣洪崪灞剧墡妤犲苯鎷伴敍灞肩瑝鐎涙顫嬫０鎴幢娑斿鎮楅敓?15 Hz閿涘牊鐦?4 鐢嶇礆閻㈩煉鎷风€规碍鈧勀侀幏鐔锋珤闁插秵鏌婂〒鍙夌厠閻㈠娼伴妴鍌涘絹閿?15 閺夈倧鎷烽敓鏂ゆ嫹?Time Trial 鐠ч鍋ｉ敍灞兼眽缁鎷?bot 閸у洤褰查柌鍥肠閿?
2. **閺嶅洨顒烽敓?RAM 閻㈢喐鍨?*閿涙碍鐦￠弶銈忔嫹閿熶粙浜鹃崗鍫嫹?RAM 閼奉亜濮╂す楣冣敀閻㈢喐鍨氶崣鍌濃偓鍐殠閿涘本濡搁崡鈥茬鏉烇附濮囪ぐ鍗炲煂閸欏倽鈧啰鍤庨敍宀冾吀閿?8/16/32 閺嶇厧鎮楅惃鍕祮瀵垳琚崚顐嫹?閿? 缁夋帒鍞撮弰顖氭儊閺堝闆嗛妴浣规Ц閸氾箓鈧棜顢戦妴浣界熅缂傛绐涚粋姹団偓浣告礀缁炬寧鏌熼崥鎴欌偓浣风瑓娑撯偓瀵垱鏌熼崥鎴濇嫲鐟欐帒瀹崇粵澶堚偓渚禪D 鐠佲剝妞傞崠鍝勭厵闁喗甯€閿涙稑涔忛崣鎶芥殔閸嶅繐顤冨鐚寸幢閹稿鏆ｉ弶銈忔嫹閿熶粙浜鹃崚鎺戝瀻鐠侇叏鎷?妤犲矁鐦?濞村鐦敓?
3. **鐟欏棜顫庡Ο鈥崇€?*閿涙瓉0 鐢悂鍣洪崺铏瑰殠閿涙背1 閸楁洖鎶氶敓?CNN閿涙背2 4 鐢冪垻閿?CNN閿涙背3 CNN + GRU閿? 鐢冨坊閸欒绱氶敍姹? 閸愯崵绮?ImageNet ResNet18/MobileNetV3 缂傛牜鐖滈崳銊ｂ偓鍌氼樋娴犺濮熸径鏉戝瀻閸掝偊顣╁ù瀣祮瀵垰鍨庣猾姹団偓浣筋潡鎼达负鈧簚arning閵嗕線鈧棜顢戦妴浣界熅缂傛ǜ鈧礁娲栫痪鎸庢煙閸氭垯鈧浇顢戞稉鍝勫帬闂呭棛鐡戦敍娑氳閸掝偄濮為弶鍐︹偓浣规啔閸嶅繐銇旈崝锝呭婢х偛宸遍敍娑楀瘜閹稿洦鐖ｉ敓?`turn_class_16` macro-F1閿涘苯鑻熼崑姘辨殌娑撯偓鐠ф盯浜炬禍銈呭级妤犲矁鐦夐敓?
4. **鐟欏嫬鍨崘宕囩摜**閿涙碍膩閸ㄥ鍨?RAM oracle 娴溠呮晸 `Perception`閿涘畭GuidancePolicy` 閻劍妯夊蹇氼潐閸掓瑥顦╅悶鍡曠喘閸忓牏楠囬妴浣界箾閿?2 鐢嶆嫹鐠併們鈧礁鍠庨崡娣偓渚€浼╅崗宥呬箯閸欏啿鍟跨粣浣碘偓浣圭槨瀵垰褰ч幎銉ょ濞嗏槄绱辨潏鎾冲毉閸ュ搫鐣剧拠宥堛€?`WRONG_WAY`閵嗕梗BACK_LEFT/RIGHT`閵嗕梗NUDGE_LEFT/RIGHT`閵嗕梗LEFT/RIGHT_NOW`閵嗕梗LEFT/RIGHT_SOON`閵嗕梗STRAIGHT`閵嗕梗NICE`閵嗕炯OW 缁撅附褰侀敓?1.3 缁夋帪绱?2 閺嶈壈顫嬮柌搴礆閿?
5. **鐠囶參鐓堕幘顓熷Г**閿涙瓪smk/speech.py` 閿?token 鏉烆剛鐓拠顓ㄧ礉閿?macOS `say` 閿?Piper 妫板嫮鏁撻幋鎰嫙缂傛挸鐡?WAV閿涘畭pygame` 閹绢厽鏂侀敍娑欐暜閹镐礁涔忛崣鍐诧紣閸嶅繑褰佺粈娲叾閿涘矁顕㈤棅鍏呯瑢閹绘劗銇氶棅鍐插瀻闁岸浜鹃妴淇檚cripts/live.py` 鐎圭偞妞傚顏嗗箚閿?4 鐢勫腹閻炲棔绔村▎鈥宠嫙閹绢厽濮ら敍灞藉綗閺堝鎹ｇ捄鎴欌偓浣告箑閺佽埇鈧礁鐣挧娑欐闂傚瓨鎸遍幎銉幢`scripts/benchmark_speech.py` 濞村鎮庨幋鎰鏉╃噦鎷?
6. **妤犲本鏁?*閿涙氨鏁ら崣顏勬儔鐠囶參鐓堕妴浣风瑝閻鏁鹃棃銏㈡畱濡剝瀚欓惄韫眽妞归箖鈹掗崨姗€妫撮悳顖涚ゴ鐠囨洩绱濈紒鐔活吀閸﹀牊鏆熼妴浣稿毉閻ｅ本鐦笟瀣ㄢ偓渚€鈧棜顢戝В鏂剧伐閵嗕焦鐦￠崚鍡涙寭鐠囶厼褰為弫鏉挎嫲鐠囶參鐓跺鎯扮箿閿涙稑顕敓?oracle 閹扮喓鐓℃稉搴ゎ潒鐟欏膩閸ㄥ绱濋柌蹇撳鐠囧棗鍩嗙拠顖氭▕鐎靛綊鈹氭す鍓佹畱瑜板崬鎼烽敓?

閸忔娊鏁弬鍥︽閿涙瓪mario-KaRRt/README.md`閵嗕梗docs/07_guidance.md`閵嗕梗docs/08_live_copilot.md`閵嗕梗docs/05_training.md`閵嗕梗docs/03_labels.md`閵嗕梗docs/04_dataset.md`閵嗕梗smk/guidance.py`閵嗕梗smk/speech.py`閵嗕梗smk/oracle.py`閵嗕梗smk/blind_driver.py`閵嗕梗scripts/live.py`閵嗕梗smk/models.py`閵嗕梗smk/inference.py`閿?

### Squad1 閻ㄥ嫬鐤勯悳甯礄閺囧鐣濋崡鏇礆

- BizHawk 閿?SNES Mario Kart閿涘ua 閹跺﹤缍嬮崜宥嗗焻閸ユ儳鍟撻敓?`latest.txt`閿涙备ython 閿?ResNet18 鐠囩儵鈧粌缍嬮崜宥呮姎 + 8 鐢冨閻ㄥ嫪绔寸敮褉鈧繐绱? 闁岸浜鹃敍澶涚礉鏉堟挸鍤?5 缁粯鏌熼敓?`HARD_LEFT / LEFT / STRAIGHT / RIGHT / HARD_RIGHT`閿涘苯顦婚崝鐘烘祮閸氭垼顫楁潏鍛И娴犺濮熼敓?
- 鐎电绻涢敓?3 鐢勵洤閻滃洤褰囬獮鍐叉綆閿涘畭Cues` 鐟欏嫬鍨崘鍐茬暰娴ｆ洘妞傞幎銉ｂ偓浣告倱娑撯偓瀵垰褰ч幎銉ょ濞嗗府鎷烽敓浠嬫娑撯偓濞堝灚妞傞梻瀛樺絹闁辨帪绱盽make_voices.py` 閿?Windows 缁崵绮虹拠顓㈢叾妫板嫮鏁撻幋鎰槨娑擃亣顫楅懝鑼畱 WAV 楠炶泛浠涘锕€褰告竟鏉垮剼閿涘畭assist.py` 閿?`winsound` 閹绢厽鏂侀敓?
- 閻╁憡鐦?`mario-KaRRt`閿涘瞼宸辩亸鎴︹偓鍡氼攽/鐠侯垳绱?閸ョ偟鍤庨弬鐟版倻缁涘顦挎禒璇插閹扮喓鐓￠妴浣规▔瀵繗顫夐崚娆忕湴閸滃矂妫撮悳顖濈槑娴煎府绱辨担鍡忊偓婊勫焻閿?閿?閺傜懓鎮?閿?鐠囶參鐓堕垾婵嬫懠鐠侯垰鐣弫杈炬嫹?
- 閸忔娊鏁弬鍥︽閿涙瓪Squad1/python/assist.py`閵嗕梗Squad1/python/make_voices.py`閵嗕梗Squad1/python/direction_model.py`閵嗕梗Squad1/lua/assist.lua`閵嗕梗Squad1/scripts/assist.ps1`閿?

### 閸欙箑顦绘稉銈勯嚋娴犳挸绨?

- `AutoMario`閿涙3C/A3G 瀵搫瀵茬€涳缚绡勯敍宀冪翻閿?NES閵嗗ァuper Mario Bros閵嗗鏁鹃棃銏㈡纯閹恒儱顒熼幐澶愭暛閿涙稐绗夐敓?Mario Kart閿涘本妫ょ拠顓㈢叾/TTS閿?
- `BlindKart`閿涙瓖ensorKart 妞嬪孩鐗稿Ο鈥茶雹鐎涳缚绡勯敍瀛?4閵嗗ario Kart 64閵嗗鏁鹃敓?閿?閿?閿?閸欑绱遍柌宥囧仯閺勵垱鏆熼幑顔碱杻瀵亽鈧焦澧滈張鐑樺閹藉嫰鐬惧Λ鎺撯偓褍鎷板Ο鈥崇€风€佃鐦敍娑欐￥鐠囶參鐓?TTS閿?

**鐎佃婀版い鍦窗閸欘垰鈧喖澹岄惃鍕仯閿?* 閼汇儱鎮楃紒顓☆洣閸︺劏顫嬬憴澶愵暕閿?閹貉冨煑娑撳﹤濮炵拠顓㈢叾閹绘劗銇氶敍灞藉讲婢跺秶鏁?`mario-KaRRt` 閻ㄥ嫬鍨庣仦鍌滅波閺嬪嫸绱欓幇鐔虹叀鏉堟挸鍤紒鎾寸€敓?`Perception`閿涘矁顫夐崚娆忕湴閸楁洜瀚拹鐔荤煑閳ユ粈缍嶉弮鎯邦嚛閵嗕浇顕╂禒鈧稊鍫氣偓婵撶礉TTS 閸欘亣绀嬬拹锝嗗Ω token 閸欐顕㈤棅绛圭礆閿涘奔绌舵禍搴㈠Ω閸愯崵绮?V8 閻ㄥ嫯娴嗛崥鎴ｇ翻閸戠儤妲х亸鍕灇閸ュ搫鐣鹃幓鎰仛鐠囧稄绱盽Squad1` 閻ㄥ嫧鈧粌缍嬮崜宥呮姎 + 閸樺棗褰剁敮褉鈧繆绶崗銉ユ嫲濮掑倻宸奸獮铏拨/閸愬嘲宓堥柅鏄忕帆閸欘垳娲块幒銉ф暏娴滃骸鍣虹亸鎴炲絹缁€鐑樺閸旑煉鎷?

## 2026-12-12閿濇粈绗呴敓?agent 娴犺濮熼敍姘礋鐢囶暕濞村瀹虫稉鈧粔鎺戞倵閻ㄥ嫰鈹氭す鑸靛瘹閿?

**閻╊喗鐖ｆ稉搴ｅЦ閹緤鎷?* 鏉堟挸鍙嗘稉鈧鐘茬秼閸撳秶浼嗘惔锕€娴橀敍宀冪翻閸戣桨姹夌猾鑽ゃ仛閺佹瑨鈧懎婀痪锔跨缁夋帒鎮楃€圭偤妾柅澶嬪閻ㄥ嫪绗佺猾缁樺瘹娴犮倧绱癆閵嗕竸+瀹革负鈧竸+閸欑偨鈧倻鏁ら柅鏃€妲搁幓鎰鐠囶參鐓堕幓鎰仛閿涘苯甯?V8 缂佈呯敾閹垫寧濯磋ぐ鎾冲閸斻劋缍旈幒褍鍩楅妴鍌氬弿缁嬪濞囬悽銊ュ嚒缂佸繐缍嶆總鐣屾畱閺佺増宓侀妴鍌涙拱閼哄倸鍑＄€瑰本鍨氬┃鎰瀮娴犺泛鎷扮拋顓犵矊缂佸嫬鎶氶梻鎾閸掓繃鐓￠敍娑樼紦闂嗗棎鈧浇顔勭紒鍐︹偓渚€鐛欓弨璺哄嚒鐎瑰本鍨氶敍宀€绮ㄩ弸婊嗩潌閺堫剝濡張顐㈢啲 [2026-12-12 閹笛嗩攽缂佹挻鐏塢(#2026-12-12閹笛嗩攽缂佹挻鐏夐崡鏇炴姎妫板嫭绁寸痪锔跨缁夋帒鎮楅惃鍕敋妞硅埖瀵氭禒銈呭嚒鐎瑰本鍨?閵嗗倹婀版禒璇插閸欘垯浜掗悪顒傜彌閿?12 閿?11 閺冦儳娈戦張顏呮降閻㈠娼版０鍕ゴ鐎圭偤鐛欏鈧仦鏇嫹?

### 1. 闁夸礁鐣鹃弫鐗堝祦娑撳骸鍨濋敓?

濞岃法鏁?V8 checkpoint 鐠佹澘缍嶉惃鍕殻閸﹀搫鍨濋崚鍡窗鐠侇厾绮?`run_01閿?8`閿涘矂鐛欓敓?`run_09閿?0`閿涘本娓剁紒鍫ｇ槑閿?`run_11閿?2`閵嗗倷绮?`SupervisedLearning/demonstrations/` 鐠囪褰囬崢鐔奉潗 NPZ閵嗗倿顩绘潪顔煎涧閻劏绻?12 娑擃亜鐖剁憴鍕敋妞硅埖鏋冩禒璁圭幢缁剧姴浜搁悧鍥唽娑撳氦绻庢导鐓庢禈閸嶅繘鍘ょ€电懓宕熼悪顒€鐡ㄩ弨淇扁偓鍌濐唶瑜版洘绨弬鍥︽閿?V8 閺夊啴鍣搁崫鍫濈瑖閵嗕胶鍩楀В鏃囩閵嗕礁鎶氶崣鐤瘱閸ユ潙鎷板В蹇曡閺佷即鍣洪妴鍌涚壋閺屻儰绗夐崥灞炬瀮娴犺埖妲搁崥锔界爱閼奉亞娴夐崥宀冨缓鏉╄鍨ㄦ径宥囨暏娴滃棗鎮撴稉鈧€涙ɑ銆傞悧鍥唽閵嗗倸褰熼敓?V8 閸欏﹤鍙鹃崚婵嗩潗閸栨牗娼堥敓?V6 閻ㄥ嫭鏆熼幑顔芥降濠ф劧绱遍弮鐘崇《绾喛顓婚張顏囶潌鏉╁洦妞傞敍灞界殺缂佹捁顔戦弽鍥﹁礋閳ユ粍妫﹂張澶庮唶瑜版洜鏆€閸戦缚鐦庢导鎵斥偓婵撶礉鐠囧瓨妲戦崣顖濆厴闁插秴褰旈敓?

### 2. 閸欘亜婀拋顓犵矊缂佸嫰鈧瀚ㄩ崗銊ョ湰 k

妫板嫯顔曢崐娆撯偓澶夎礋閺佸瓨鏆?54閿?6 鐢嶇礄閹稿銆嶉敓?59.7275 FPS 閿?0.90閿?.11 缁夋帪绱氶妴鍌欏瘜鐎圭偤鐛欐担璺ㄦ暏閸欘垶鈧劖娼弽绋款嚠閻ㄥ嫯顔囪ぐ鏇烆嚠閿涙艾婀崥灞肩閺夈倧鎷烽敓鐣岀敾鏉炪劏鎶楁稉顓ㄧ礉閼?`frame_numbers[j] - frame_numbers[i] == k`閿涘奔绗?j 閻ㄥ嫬濮╂担婊冨隘闂傛挳娼粚鎭掆偓涔asks[j]` 鐏炵偘绨稉澶岃閿涘瞼鏁撻敓?`frames[i] 閿?masks[j]`閵嗗倸鍘戠拋姝岀箹濞堜絻鍤滈悞鍫曗敋妞规湹鑵戦柅鏃€宕查柨顔衡偓鍌濇崳閻愮懓娴橀敓?recorder 閸︺劎娅ョ拋鏉垮З娴ｆ粏鎹ｆ慨瀣姎閸撳秹鍣伴梿鍡礉閸ョ姵顒?k 閿?*娑撱倖娼崝銊ょ稊鐠佹澘缍嶇挧宄邦潗鐢呮畱闂傛挳娈?*閿涘苯鐤勯梽鍛焻閸ユ崘鍤﹂惄顔界垼閹稿鏁惃鍕闂傛潙褰查懗鑺ユ箒閸嬪繐妯婇妴鍌欑箽閻ｆ瑦顒濋梽鎰煑閿涙稐绗夋禒銉ユ祼鐎规碍鏆熺紒鍕攽閺佽埇鈧浇绻庨柇鏄徦夋鎰灗婢跺秴鍩楅弽鍥╊劮閸戞垶鐗遍張顒婃嫹?

閸掓繃鐓￠悽銊ф畱閿?`run_01閿?8`閵嗗倷绗呯悰銊︽Ц閺冨爼妫块幋鍐叉嫲閻╊喗鐖ｉ幐澶愭暛濠娿倧鎷烽敓鍊燁潐閸掓瑧娈戦崐娆撯偓澶嬫殶閿涘苯鐨婚張顏堚偓鎰唽閸撴棃娅庢径宥勭秴閵嗕礁鐣挧娑樻嫲闁插秴顦叉潪銊ㄦ姉閿?

| k閿涘牆鎶氶敓?| 54 | 55 | 56 | 57 | 58 | 59 | 60 | 61 | 62 | 63 | 64 | 65 | 66 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 鐠侇厾绮岄崐娆撯偓澶婎嚠 | 5 | 2 | 3,532 | 2,620 | 130 | 115 | 4 | 4 | 1,871 | **4,245** | 66 | 207 | 2 |

**妫ｆ牭鎷?k=63閿涘瞼瀹?1.055 缁夋帪鎷?* 閸忔湹鑵戦惄纾嬵攽 2,504閵嗕礁涔忛敓?1,114閵嗕礁褰搁敓?627閵嗗倹澧界悰灞绢劄閿?3 閸氬骸婀拋顓犵矊缂佸嫰鍣哥粻妞剧瑐鐞涱煉绱濇禒搴濈瑏缁娼庨張澶庮洬閻╂牜娈?k 娑擃厼褰囬張澶嬫櫏鐎佃鏆熼張鈧径姘斥偓鍜冪幢楠炲啿鐪弮璺哄絿閿?60 閺堚偓鏉╂垼鈧拑绱濋崘宥呴挬鐏炩偓閸欐牞绶濋敓?k閵嗗倿鏀ｇ€规矮绔撮敓?k 閸氬骸顕幍鈧張澶嬬槷鐠ф稓绮烘稉鈧惔鏃傛暏閿涘奔绗夐弽瑙勫祦濞村鐦崙鍡嫹閻滃洦鏁?k閵嗗倽瀚㈤惍鏃傗敀閳ユ粍鐓囩敮褎瀵旂紒顓犳晸閺佸牏娈戦幐澶愭暛閳ユ繐绱濋崣顖氬綗閻劌灏梻纾嬵洬閻╂牕鐣炬稊澶涚幢娓氬顩?k=59 閿?6,397 娑擃亣顩惄鏍р偓娆撯偓澶涚礉閼板瞼绨跨涵顔款唶瑜版洖顕崣顏呮箒 115 娑擃亗鈧倷琚辩粔宥堫吀閺佹澘娲栫粵鏂剧瑝閸氬矂妫舵０姗堢礉閸掑棗绱戦幎銉ユ啞閿?

### 3. 瀵ゆ椽娉︽稉搴ㄧ崣閿?

闁劖鏋冩禒鑸殿梾閺屻儱娴橀崓蹇嬧偓浣瑰瘻闁款喓鈧礁鎶氶崣閿嬫殶缂佸嫰鏆辨惔锔肩礉鐠囧棗鍩嗛棃鐐插礋鐠嬪啫鎶氶崣鏋偓浣割槻娴ｅ秲鈧焦顒滃蹇曠波閺夌喎鎷扮拋鏉跨秿娑擃厽鏌囬敍灞惧瘻鏉╃偟鐢诲В鏃囩濞堢敻鍘ょ€靛箍鈧倸鍘涢悽銊ュЗ娴ｆ粈缍呯悰銊︾壋鐎圭偞鏌熼崥鎴礉瑜版挸澧犻弬鍥︽閿?1=A閿?3=A+瀹革讣鎷?7=A+閸欑偨鈧倻娲伴弽鍥︾瑝閸︺劋绗佺猾鑽ゆ畱閺嶉攱婀伴幐澶婂斧閸ョ姾顓搁弫鑸偓鍌濈翻閸戠儤鐦＄€靛湱娈戝В鏃囩閵嗕浇顢戦敓?i/j閵嗕浇鎹ｅ銏犳姎閵嗕共閵嗕礁缍嬮崜宥呭挤閺堫亝娼甸崝銊ょ稊閵嗕線娉﹂崥鍫幢閸氬奔绔寸挧椋庡仯閻ㄥ嫰鍣告径宥堫唶瑜版洖褰х拋鈥茬濞嗗府鎷烽敓鑺ョ槨缁粯濞?10 娓氬绱濇导妯哄帥閺嶅憡鐓℃禒搴ｆ纯鐞涘苯绱戞慨瀣祮閵嗕焦宕查崥鎴欌偓浣稿毉瀵垰娲栧锝嗘閻ㄥ嫯鎹ｉ悙鐟版禈閵嗕胶娲伴弽鍥ф禈閸欏﹪鍋︽潻鎴炲瘻闁款喛顔囪ぐ鏇樷偓鍌濆閸欘亝婀佺拋鏉跨秿閺冭泛绨崣顖炵崣鐠囦緤绱濋崷銊﹀Г閸涘﹣鑵戝▔銊︽閹搭亜娴橀惃鍕杽闂勫懏娲曢崗澶嬫閸掔粯婀惌銉嫹?

### 4. 鐠烘垵鐔€缁惧尅绱濋崘宥堫唲缂佸啩绔存稉顏勨偓娆欐嫹?

鐎电懓鎮撴稉鈧幍鐟扮秼閸撳秴娴橀崓蹇ョ礉閻劌鍠曢敓?V8 閻ㄥ嫬缍嬮崜宥呭З娴ｆ粏绶崙娲暕濞村姹夌猾缁樻弓閺夈儱濮╂担婊愮礉瀵版鍩屾稉鏄忣洣鐎靛湱鍙庨敍娑樺綗閹躲儲鈧崵瀵界拋顓犵矊缂佸嫬顦块弫鎵閻ㄥ嫭鍨氱紒鈹库偓鍌氼槻閿?V8 閺夊啴鍣搁敍灞芥躬閺傛壆娲拌ぐ鏇☆唲缂佸啫宕熼悪顒傛畱閸撳秶鐏崚鍡欒閸ｃ劊鈧倽绶崗銉ょ矝閿?`uint8[160,240]` 閸楁洖鎶氶敍灞筋槻閻劌甯張澶婄秺娑撯偓閸栨牓鈧椒绨叉稉顏勫讲鐠侇厾绮岀仦鍌氭嫲娑撳琚崝銊ょ稊閺勭姴鐨犻妴鍌氱紦鐠侇噣顩绘潪顔炬暏 Adam閵嗕礁顒熸稊鐘靛芳 0.0001閵嗕攻atch 64閵嗕焦瀵滅拋顓犵矊閺嶅洨顒锋０鎴烆偧閸旂姵娼堥惃鍕唉閸欏鍠岄妴涔籩ed 2026閵嗕椒绗傞敓?10 epochs閵嗗倹鐦℃潪顔款唶瑜版洟鐛欑拠渚€娉?macro-F1 閸滃奔绗佺猾璇插将閸ョ偟宸奸敍灞间簰妤犲矁鐦?macro-F1 閿?checkpoint閿涘苯鎮撻崚鍡涒偓澶庣窛閺冣晞鐤嗗▎甯嫹閿熷€燁唶瑜版洝顔勭紒鍐ㄦ嚒娴犮們鈧焦娼堥柌宥嗘降濠ф劑鈧共 閸滃苯鐤勯梽鍛村帳缂冾喓鈧倸褰ч崚鍡樼€介張顏呮降閹稿洣鎶ら敍宀勵暕濞村绶崙鐑樺复鐠囶參鐓舵０鍕啞閿涘奔绗夌粩瀣祮娴ｆ粈璐熼懛顏勫З妞归箖鈹掗幐澶愭暛閹笛嗩攽閿?

### 5. 閸︺劎鏆€閸戠儤鐦挧娑樺灲閺傤厼鐣犻弰顖氭儊閻喐顒滈垾婊勫絹閸撳稄鎷?

闁夸礁鐣鹃弶鍐櫢閸氬簼绔村▎銈忔嫹閿熸枻鎷?`run_11閿?2`閿涘奔绗佹稉顏呮煙濞夋洑濞囬悽銊ф祲閸氬矁绶崗銉ｂ偓浣圭垼缁涙儳鎷伴崚鍡樼槤閵嗗倿鈧劕婧€閸欏﹥鐪归幀缁樺Г閸涘﹥璐╁ǎ鍡欑叐闂冪偣鈧沟acro-F1閵嗕焦婀弶銉ヤ箯閿?閸欏疇娴嗛崣顒€娲栭悳鍥风礄濮濓綇鎷烽敓?閹粯鏆熼敍澶涚礉娴犮儱寮烽張顏呮降娑撹櫣娲跨悰灞炬鐠囶垱濮ゆ潪顒€闆嗛惃鍕槷娓氬鈧倸宕熼敓?*瑜版挸澧犳禍铏硅閿?A閵嗕焦婀弶銉ョ杽闂勫懓娴嗛敓?*閻ㄥ嫭鐗遍張顒婄礉缂佺喕顓告稉銈囶潚濡€崇€烽崥鍕殰閸掋倕顕锔衡偓浣稿礁閻ㄥ嫭鏆熼柌蹇ョ礉娴犮儱寮烽弬鐗埬侀崹瀣╂叏濮濓絽鎷伴弬鏉款杻閻ㄥ嫰鏁婄拠顖樷偓鍌滄暰闂堛垻娴夐柇姹団偓浣虹崶閸欙綁鍣搁崣鐙呯礉閹躲儱鎲″В鏃囩閺佹澘寮烽悪顒傜彌閸忋儱闆嗘禍瀣╂閺佸府绱遍崥灞肩娑擃亜闆嗛惃鍕箾缂侇厼鎳℃稉顓炲涧缁犳ぞ绔村▎鈥茬皑娴犺翰鈧倽瀚㈤弻鎰簚缂傚搫鐨稉鈧猾浼欑礉閸愭瑦妲戦崚鍡樼槤娑撴椽娴傞妴鍌氭礀閺€鎯у綌閸旂姴缍嬮崜宥呮禈閵嗕線顣╁ù瀣窗閺嶅洦妞傞梻娣偓浣哥秼閿?V8 鏉堟挸鍤妴浣稿閻粯膩閸ㄥ绶崙鍝勬嫲閺堫亝娼甸惇鐔舵眽閹稿鏁敓?

### 6. 娴溿倓绮稉搴″枀閿?

娑撳鐖?agent 閹笛嗩攽妫ｆ牞鐤嗙拋顓犵矊閸欏﹤鎮楃紒顓炰簳鐠嬪啯妞傞敍灞间簰[閸撳秶鐏憴鍡氼潕濡€崇€风拋顓犵矊娑撳骸鎮楃拋顓犵矊閻╊喗鐖ｆ稊顩?FutureAction_Goal.md)娑撳搫鐣弫瀛樼ウ缁嬪鈧倹鏌婃晶鐐存珮闁氨鐢荤拋顓烆嚠閻撗傜瑢閸ヤ即姣︽禍瀣╂閸氬氦顔勭紒鍐跨礉娑撱倛鐤嗛崐娆撯偓澶愭敚鐎规艾鎮楅崗杈╂暏娑撯偓濞嗏剝娓剁紒鍫嫹閿熷€熺槑閿?

閸ョ偛锝炲〒鍛閿?k 閹殿偅寮跨悰銊ｂ偓浣规付閿?k 閸欏﹦顫楅弫鑸偓浣告倗闂嗗棗鎮?閸斻劋缍旈弫浼村櫤閵嗕焦鏆熼幑顔界閸楁洏鈧椒琚辨稉顏吥侀崹瀣畱閺嶅洩鐦戦妴浣稿讲婢跺秶骞囬崨鎴掓姢閵嗕線鈧劖鐗遍張顒冪槑娴兼媽銆冮崪宀冨殾鐏忔垳绔寸紒鍕灲閿?閸掋倝鏁婇惃鍕弳瀵垳澧栧▓鐐光偓鍌濆閸撳秶鐏Ο鈥崇€烽崷銊ヤ箯閸欏疇娴嗛崗銉ラ泦娴滃娆㈡稉濠傛綆濮ｆ柨缍嬮敓?V8 婢舵艾鍨界€电櫢绱濇稉鏃€婀弶銉ф纯鐞涘瞼娈戠拠顖涘Г閻滃洣绗夐崡鍥风礉閸欘垵绻橀崗銉嚔闂婃娊顣╅崨濠呬粓鐠嬪啨鈧倽瀚㈤弬鐟版倻閺€鍓佹抄娑撳秳绔撮懛瀛樺灗鐠囶垱濮ゆ晶鐐插閿涘苯鍨崙杞版唉閹诡澀绨℃径姘毌濮濓綇鎷烽幓鎰仛娑撳氦顕ら幎銉礉閸愬秴鍠呯€规碍妲搁崥锔藉复閸忋儯鈧倹鐗遍張顑跨瑝鐡掕櫕妞傞幎銉ユ啞鐠囦焦宓佹潏鍦櫕閿涙稒婀版潪顔荤瑝鏉╄棄濮炶ぐ鏇炲煑閿涘奔绡冩稉宥勪簰濞村鐦紒鎾寸亯閸欏秴顦查柅澶嬪 k閿?

## 2026-12-12閿濇粍澧界悰宀€绮ㄩ弸婊愮窗閸楁洖鎶氭０鍕ゴ缁撅缚绔寸粔鎺戞倵閻ㄥ嫰鈹氭す鑸靛瘹娴犮倧绱欏鎻掔暚閹存劧绱?

**閻樿埖鈧緤绱?* 瀹稿弶瀵?[FutureAction_Goal.md](FutureAction_Goal.md) 鐎瑰本鍨氬娲肠閵嗕胶顑囨稉鈧潪顔煎閻粯膩閸ㄥ鈧焦娅橀柅姘辩敾鐠侇厹鈧礁娲堕梾鍙ョ皑娴犺泛鎮楃拋顓犵矊閸滃奔绔村▎鈥崇殱鐎涙ɑ绁寸拠鏇樷偓鍌涙弓閺傛澘顤冭ぐ鏇炲煑閿涙稒绁寸拠鏇㈡肠閸欘亜婀崗銊╁劥 checkpoint 閸愯崵绮ㄩ崥搴㈢叀閻绔村▎鈽呯礉濞屸剝婀侀悽銊︾ゴ鐠囨洜绮ㄩ弸婊愭嫹?k閵嗕浇鐨熼梼鍫濃偓鍏煎灗闁插秷顔勯妴鍌涙煀婢х偘鍞惍浣风秴閿?`SupervisedLearning/future_build.py`閵嗕梗future_train.py`閵嗕梗future_eval.py`閵嗕梗future_infer.py`閵嗕梗src/future_action.py`閿?

**閻滎垰顣ㄦ稉搴ｅ閺堫剨鎷?* 妞ゅ湱娲伴敓?`E:\exchange-epfl\Machine_Learning\Project2`閿涙稖顔勭紒鍐箚閿?`D:\Anaconda\python.exe`閿涘yTorch 2.2.1閿涘瓔UDA 閸欘垳鏁ら敍娌? 閺夊啴鍣?SHA256 `ed4c8257閿?14726d`閵嗗倹鏆熼幑顔界閿?SHA256 `d7e07ee1閿?5365f`閿涘矂鍘ょ€佃鏋冮敓?SHA256 `6646daae閿?54c6b`閿?

### 1. 閺佺増宓侀妴浣稿灊閸掑棔绗岄張鈧敓?k

濞岃法鏁?V8 checkpoint 閻ㄥ嫭鏆ｉ崷鍝勫灊閸掑棴绱扮拋顓犵矊 `run_01閿?8`閵嗕線鐛欓敓?`run_09閿?0`閵嗕焦绁撮敓?`run_11閿?2`閵嗗倸褰ч敓?12 娑擃亜鐖剁憴鍕敋閿?NPZ閿涙矖recovery_*`閵嗕梗pairs_approx*` 閿?`old_corrections` 閺堫亣绻橀崗銉ф磧閻絾鏆熼幑顔衡偓渚糚Z 濞屸剝婀侀悥鑸电槷鐠ф稑鐡у▓纰夌礉`run_id` 閸楀啿缍嶉崚鑸电垼鐠囧棴绱遍張顏勫絺閻滀即鍣告径宥堝缓鏉╁湱绮嶉妴淇? 閻ㄥ嫬鍨垫慨瀣閺夈儲绨?V6 閺堫亣鍏橀悪顒傜彌閺嶇鐤勯敍灞芥礈濮濄倖婀版潪顔剧波鐠佺儤瀵滈垾婊勬＆閺堝顔囪ぐ鏇犳殌閸戦缚鐦庢导鎵斥偓婵囧Г閸涘绱濇稉宥咁吅缁夌増鏌婇悳鈺侇啀閹存牗鏌婄挧娑壕濞夋稑瀵查敓?

濞撳懏绀傞崥搴″涧閸︺劏顔勭紒鍐矋閿?k閿涙碍瀵滈崥灞肩鏉╃偟鐢诲▓闈涘敶 `frame_numbers[j] = frame_numbers[i] + k` 娑撴梻娲伴弽鍥уЗ娴ｆ粌鐫橀敓?`{A, Right+A, Left+A}` 闁板秴顕妴鍌滅波閺嬫粌顩ф稉瀣剁窗

| k | 54 | 55 | 56 | 57 | 58 | 59 | 60 | 61 | 62 | 63 | 64 | 65 | 66 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 閺堝鏅ラ敓?| 5 | 2 | 3,532 | 2,620 | 130 | 115 | 4 | 4 | 1,871 | **4,245** | 66 | 207 | 2 |
| A | 0 | 0 | 2,052 | 1,550 | 72 | 66 | 0 | 0 | 1,071 | **2,504** | 37 | 121 | 0 |
| Right+A | 0 | 0 | 525 | 393 | 21 | 14 | 0 | 0 | 288 | **627** | 12 | 26 | 0 |
| Left+A | 5 | 2 | 955 | 677 | 37 | 35 | 4 | 4 | 512 | **1,114** | 17 | 60 | 2 |
| 瑜版挸澧?A閳帒涔?| 4 | 1 | 559 | 386 | 20 | 20 | 3 | 3 | 309 | **673** | 10 | 34 | 1 |
| 瑜版挸澧?A閳帒褰?| 0 | 0 | 298 | 212 | 10 | 6 | 0 | 0 | 171 | **340** | 4 | 12 | 0 |
| 鐟曞棛娲婄拋顓犵矊閿?| 1 | 1 | 8 | 8 | 7 | 7 | 1 | 1 | 8 | **8** | 7 | 7 | 1 |

**闁夸礁鐣?k=63閿?.055 s閿涘鎷?* 娑撳琚柈鑺ユ箒閺嶉攱婀伴惃鍕偓娆撯偓澶夎厬鐎瑰啯婀侀弫鍫濐嚠閺堚偓婢舵熬绱遍敓?12 閿?12 閺冦儱鍨甸弻銉﹀笓閸氬秳绔撮懛杈剧礉濞撳懏绀傞張顏呮暭閸欐﹢鈧瀚ㄩ妴鍌炴肠閸氬牊鏆熼柌蹇ョ窗

| 闂嗗棗鎮?| 閿?| A | Right+A | Left+A | 瑜版挸澧?A閳帒涔?| 瑜版挸澧?A閳帒褰?|
|---|---:|---:|---:|---:|---:|---:|
| 鐠侇厾绮?| 4,245 | 2,504 | 627 | 1,114 | 673 | 340 |
| 妤犲矁鐦?| 1,096 | 659 | 148 | 289 | 188 | 74 |
| 濞村鐦?| 1,056 | 616 | 154 | 286 | 181 | 69 |

**瀵ゆ椽娉﹂弽锟犵崣閿?* 闁插秴顦?`(run,i,j)` 0閿涘苯鎶氬顔荤瑝閿?k 0閿涘矁娉曢敓?0閿涘矂娼▔鏇犳窗閿?0閿涙稐绗夌憴鍕灟鐢囨？闂呮柣鈧浇娉曞▓鍨珕缂佹縿鈧竸閳帒涔忛弽鍥╊劮娑撳閲滈崡鏇熺ゴ闁俺绻冮妴鍌涚槨缁粯濞?10 鐎电懓鍙?30 鐞涘矁顫?`future_action/data/spot_check.csv`閵嗗倹澧嶉張澶庮唲缂佸啫顕銈忔嫹閿?`frame_j - frame_i = 63`閿涘矁绶崗銉ュ涧閿?`frames[i]`閿涘本鐖ｇ粵鎯у涧閿?`masks[j]`閵嗗倹鍩呴崶鐐磿閸忓鍩岄幐澶愭暛閻ㄥ嫮婀＄€圭偛娆㈡潻鐔剁矝閺堫亞鐓￠敍瀹?閺勵垯琚遍弶鈥冲З娴ｆ粏顔囪ぐ鏇℃崳婵鎶氶惃鍕？闂呮棑鎷?

### 2. 鐠侇厾绮岄柊宥囩枂娑撳孩娼堥敓?

缁楊兛绔存潪顔荤矤 V8 閸忓娈曢敍灞肩安娑擃亜褰茬拋顓犵矊鐏炲倸鍙忛柈銊ヤ簳鐠嬪喛绱辩拋顓犵矊閸撳秴鎮撻崶鐐槷鐎电懓鍘犻梾鍡曠瑢閿?V8閿涘本娓堕敓?logit 閿?0.0閵嗗倸濮為弶鍐ф唉閸欏鍠岄惃鍕瑏缁粯娼堥柌宥勮礋 `[A 0.4143, Right+A 1.6545, Left+A 0.9312]`閿涘瞼鏁遍獮鎻掑櫍鐠侇厾绮岀紒鍕窗閺嶅洭顣堕弫鎷岊吀缁犳ぜ鈧精dam閿涘r 1e-4閿涘異atch 64閿涘瘍eight decay 1e-4閿涘畳ropout 0.05閿涘eed 2026閿?0 epochs閿涘苯鍙?670 濞嗏剝娲块弬甯幢閹稿鐛欓敓?macro-F1 闁膩閿涘本娓舵担宕囶儑 7 鏉烆噯绱濇宀冪槈 macro-F1 0.5157閿?

閸氬氦顔勭紒鍐ㄦ綆娴犲海顑囨稉鈧潪顔芥付娴ｈ櫕娼堥柌宥呭毉閸欐埊绱漧r 2e-5閿涘異atch 64閿? epochs閿涘苯鍙?335 濞嗏剝娲块弬甯礉濞岃法鏁ゆ＃鏍枂缁鍩嗛弶鍐櫢閸滃矂鐛欑拠渚€鈧膩閵嗗倹娅橀柅姘辩敾鐠侇厽娓舵担宕囶儑 4 鏉烆噯绱濇宀冪槈 macro-F1 0.4839閵嗗倸娲堕梾鍙ョ皑娴犺泛鎮楃拋顓犵矊娴ｈ法鏁?1,612 娑擃亜娲堕敓?閸忔娊鏁€电櫢鎷?14 娑擃亙绨ㄦ禒璁圭礄濠曞繑濮ら崗銉ラ泦 239 娑擃亗鈧焦濮ら敓?45 娑擃亗鈧焦顒滅涵顔煎彠闁款喖闆?165 娑擃亷绱遍弽閿嬫拱缁鐎烽敓?825 娑擃亞娲块柆鎾诡嚖閹躲儱顕敍澶涚幢濮ｅ繑澹?75% 鐢瓕顫?+ 25% 閸ヤ即姣﹂敍灞剧槨娴滃娆㈠В蹇氱枂閺堚偓婢舵岸鍣搁敓?3 濞嗏槄绱遍張鈧担宕囶儑 1 鏉烆噯绱濇宀冪槈 macro-F1 0.4308閵嗗倸娲堕梾鐐潨娑撳酣鈧劘鐤嗛弮銉ョ箶閿?`future_action/log/hard_pool_20261212_103402.csv` 閸滃苯鎮撻惄顔肩秿鐠侇厾绮岄弮銉ョ箶娑擃叏鎷?

| 閺夊啴鍣?| 閺傚洣娆?| 閺堚偓娴ｅ疇鐤?| 妤犲矁鐦?macro-F1 | SHA256 |
|---|---|---:|---:|---|
| 缁楊兛绔存潪顔煎閿?| `future_action/checkpoints/future_action_k63.pt` | 7 | 0.5157 | `eea187ca閿?1f1f0c8` |
| 閺咁噣鈧氨鐢婚敓?| `future_action/checkpoints/future_action_k63_normal.pt` | 4 | 0.4839 | `55331cb0閳ヮ泲1d69e` |
| 閸ヤ即姣︽禍瀣╂閸氬氦顔勯敓?| `future_action/checkpoints/future_action_k63_hard.pt` | 1 | 0.4308 | `19a62cf8閳ヮ泧2c96286` |

### 3. 鐏忎礁鐡ㄥù瀣槸閿涘澁un_11閿?2閿涘奔绔村▎銈忔嫹閿熸垝鍙婇敍?

閹碘偓閺堝鏌熷▔鏇炲彙閿?1,056 娑擃亝绁寸拠鏇烆嚠閵嗕礁鎮撴稉鈧?k閵嗕礁鎮撴稉鈧潏鎾冲弳閸滃瞼婀＄€圭偞婀弶銉ュЗ娴ｆ嚎鈧倷绨ㄦ禒璺哄經瀵板嫸绱版禒搴ょ箾缂侇厾銇氶弫娆庤厬閿?A閳帒涔?閸欏啿鍨忛幑銏犵暰娑斿绨ㄦ禒璁圭幢濮ｅ繋閲滄禍瀣╂閸欘亜褰囬惄顔界垼鐞涘矁绐涢崚鍥ㄥ床瀵偓婵娓舵潻鎴欌偓浣风瑬瑜版挸澧犳禒宥勮礋 A 閻ㄥ嫪绔寸€甸€涚稊娑撴椽鏁嬮悙鐧哥礉濮ｅ繋绨ㄦ禒鎯扮槑閸掑棔绔村▎鈽呯幢閺堫亣顩惄鏍︾皑娴犺泛褰熼幎銉嫹?

| 濡€崇€?| 濞村鐦敓?| macro-F1 | 瀹革箑褰敓?| 閸欏啿褰敓?| 閻╃顢戠拠顖涘Г閿?| 瀹革箑闆嗘禍瀣╂閸涙垝鑵?閸欘垵鐦庨敓?| 閸欏啿闆嗘禍瀣╂閸涙垝鑵?閸欘垵鐦庨敓?|
|---|---:|---:|---:|---:|---:|---:|---:|
| 婢舵碍鏆熺猾浼欑礄A閿?| 1,056 | 0.2456 | 0.0 | 0.0 | 0.0 | 0/63 | 0/40 |
| 閸愯崵绮?V8 | 1,056 | 0.3418 | 0.3566 | 0.2143 | 0.5276 | 12/63 | 7/40 |
| 缁楊兛绔存潪顔煎閿?| 1,056 | **0.4948** | 0.4371 | 0.4805 | **0.3912** | **18/63** | **19/40** |
| 閺咁噣鈧氨鐢婚敓?| 1,056 | 0.4849 | 0.5699 | 0.5844 | 0.5471 | 22/63 | 21/40 |
| 閸ヤ即姣︽禍瀣╂閸氬氦顔勯敓?| 1,056 | 0.4279 | 0.6399 | 0.7143 | 0.7419 | 30/63 | 26/40 |

**娑撳閲滈張鈧張澶嬪壈娑斿娈戦弫鏉跨摟閿?* 缁楊兛绔存潪顔界ゴ閿?macro-F1 0.4948閿涘矂鐝禍搴″枙閿?V8 閿?0.3418 閸滃苯顦块弫鎵閿?0.2456閿涙稑涔忛崣鍐插弳瀵垯绨ㄦ禒璺烘嚒閿?18/63 閿?19/40閿涘矂鐝敓?V8 閿?12/63 閿?7/40閿涙稓娲块柆鎾诡嚖閹躲儳宸?39.1%閿涘奔缍嗛敓?V8 閿?52.8%閵嗗倷绲剧粭顑跨鏉烆喕绮涘蹇斿竴婢堆囧劥閸掑棗鍙嗗顖ょ礉閻╂挳浜鹃敓?5 濞嗭紕瀹抽敓?2 濞嗐倧鎷烽敓鑺ュГ閿涘奔绗夐懗钘夌秼娴ｆ粌褰查棃鐘活暕閸涘鎷?

**閺堫亣顩惄鏍︾皑娴犺鎷?* 瀹革箑闆嗘禍瀣╂閹粯鏆?87閿涘苯褰茬拠鍕瀻 63閿涘本婀憰鍡欐磰 24閿涙稑褰稿顖欑皑娴犺埖鈧粯鏆?70閿涘苯褰茬拠鍕瀻 40閿涘本婀憰鍡欐磰 30閵嗗倹婀憰鍡欐磰娑撳秶鐡戞禍搴暕濞村鏁婇敍宀冣偓灞炬Ц濞屸剝婀侀垾婊冪秼閸撳秳绮涢敓?A閵嗕胶娲伴弽鍥攽閸︺劌闆嗛崘鍛偓婵堟畱閸氬牊鐗搁柨姘卞仯閿?

**鐎圭偤妾幓鎰闁插骏绱欐禒鍛嚒娑擃厺绨ㄦ禒璁圭礆閿?* 缁楊兛绔存潪顔间箯瀵垯鑵戞担宥嗘殶 1.055 s閿?.519閿?.055 s閿涘绱濋崣鍐查泦娑擃厺缍呴敓?0.938 s閿?.636閿?.055 s閿涘绱辨潻娆愭Ц娴犲氦绶崗銉唶瑜版洖鎶氶崚鎵埂鐎圭偠娴嗛崥鎴ｆ崳婵鎶氶惃鍕獩缁備紮绱濇稉宥嗘Ц缂佺喍绔寸€癸絿袨閹绘劕澧犻敓?k 鐢嶆嫹?

**闁劕婧€娑撯偓閼峰瓨鈧嶆嫹?* `run_11`閿涙氨顑囨稉鈧敓?macro-F1 0.4889閵嗕礁涔?閸欏厖绨ㄩ敓?10/30 閿?9/19閵嗕胶娲块柆鎾诡嚖閿?0.400閿涙矂8 閿?0.3115閿?/30 閿?2/19閿?.529閵嗕繖run_12`閿涙氨顑囨稉鈧敓?0.5008閿?/33 閿?10/21閿?.383閿涙矂8 閿?0.3707閿?/33 閿?5/21閿?.526閵嗗倻顑囨稉鈧潪顔兼躬娑撱倕婧€闁垝绱敓?V8閵嗗倹娅橀柅姘辩敾鐠侇厼鎷伴崶浼存閸氬氦顔勭紒鍐ㄦ躬娑撱倕婧€闁姤褰佹妯圭啊娴滃娆㈤崨鎴掕厬閿涘奔绲炬稊鐔煎厴閸︺劋琚遍崷鐑樺絹妤傛ü绨￠惄鎾壕鐠囶垱濮ら敓?

**闁劒绶ラ崣妯哄閿?* 缁楊兛绔存潪顔炬祲閿?V8閿?13 娑擃亪鏁婄拠顖氬綁濮濓綇鎷烽敓?65 娑擃亝顒滅涵顔煎綁闁挎瑨顕ら敓?2 娑擃亜涔忛崣铏Г閸欏稄绱遍幐澶屾埂鐎圭偟琚敍瀛?閿?+195/閿?11閿涘苯褰搁敓?+48/閿?閿涘苯涔忛敓?+70/閿?7閵嗗倹娅橀柅姘辩敾鐠侇厾娴夌€靛湱顑囨稉鈧潪顕嗙窗+54/閿?6閿? 娑擃亜涔忛崣铏Г閸欏稄绱?6 娑擃亖鈧粌顕崣姗€鏁婇垾婵嗗弿闁劍妲搁張顏呮降閻╃顢戦妴鍌氭炊闂呮儳鎮楃拋顓犵矊閻╃顕粭顑跨鏉烆噯绱?94/閿?16閿? 娑擃亜涔忛崣铏Г閸欏稄绱?16 娑擃亖鈧粌顕崣姗€鏁婇垾婵嗗弿闁劍妲搁張顏呮降閻╃顢戦敍娑楃皑娴犺泛鎳℃稉顓炲櫍閿?19 娑擃亷绱濇担鍡楊樋閿?216 娑擃亞娲块柆鎾诡嚖閹躲儲鐗遍張顑锯偓鍌氭炊闂呮儳鎮楃拋顓犵矊閻╃顕弲顕€鈧氨鐢荤拋顓ㄧ窗+42/閿?22閿? 娑擃亜涔忛崣铏Г閸欏秲鈧倸甯慨瀣偓鎰壉閺堫剝銆冮敓?`future_action/eval/per_sample.csv`閿?

**閹存劕濮?婢惰精瑙﹂崶鐐存杹閿?* 閹存劕濮涙笟瀣剁窗`run_12` 鏉堟挸鍙嗛敓?368閵嗕胶娲伴弽鍥攽 378閿涘瞼婀＄€圭偞婀敓?`Right+A`閿涙矂8 閸滃瞼顑囨稉鈧潪顔藉Г `A`閿涘苯娲堕梾鎯ф倵鐠侇厾绮岄敓?`Right+A`閵嗗倸銇戠拹銉ょ伐閿涙瓪run_12` 鏉堟挸鍙嗛敓?365閵嗕胶娲伴弽鍥攽 375閿涘瞼婀＄€圭偞婀敓?`A`閿涙稓顑囨稉鈧潪顔藉Г `A`閿涘8閵嗕焦娅橀柅姘辩敾鐠侇厼鎷伴崶浼存閸氬氦顔勭紒鍐厴閿?`Left+A`閵嗗倸娴橀敓?`future_action/eval/panels/success_run_12_i368_j378_trueRight+A.bmp` 閿?`future_action/eval/panels/failure_run_12_i365_j375_trueA.bmp`閿?

### 4. 缂佹捁顔戦妴浣稿枀缁涙牔绗岀拠浣瑰祦鏉堝湱鏅?

**瑜版挸澧犻悽濠氭桨閺勵垰鎯侀崠鍛儓鐡掑厖浜掗幓鎰閸掋倖鏌囨潪顒€鎮滈惃鍕繆閹垽绱?* 闁劌鍨庨崠鍛儓閿涙氨顑囨稉鈧潪顔芥▔閽佹ぞ绱禍搴″枙閿?V8 閸滃苯顦块弫鎵閿涘矁顕╅弰搴ｆ暰闂堛垺婀侀崣顖滄暏娣団€冲娇閿涙稐绲惧锕€褰搁崗銉ラ泦閸欘亜鎳℃稉顓犲 29% 閿?48% 閻ㄥ嫬褰茬拠鍕瀻娴滃娆㈤敍宀€娲块柆鎾诡嚖閿?39%閿涘矁绻曟稉宥堝喕娴犮儱宕熼悪顒佹暜閹炬垵褰查棃鐘垫畱鐠囶參鐓舵０鍕啞閿?

**闁藉牆顕幀褍鎮楃拋顓犵矊閸忚渹缍嬫径姘櫝閸ョ偘绨￠崫顏勫殤娑擃亜闆嗛妴浣风帛閸戣桨绨℃径姘毌濞嗭紕娲块柆鎾诡嚖閹躲儻绱?* 閸ヤ即姣﹂崥搴ゎ唲缂佸啯濡稿锕€闆嗛崨鎴掕厬閿?18 閹绘劕鍩?30閿?12閿涘鈧礁褰稿顖欑矤 19 閹绘劕鍩?26閿?7閿涘绱濇禒锝勭幆閺勵垳娲块柆鎾诡嚖閹躲儳宸奸敓?39.1% 閸楀洤鍩?74.2%閿?35.1 娑擃亞娅ㄩ崚鍡欏仯閿涘绱?16 娑擃亝婀弶銉ф纯鐞涘本鐗遍張顒冾潶閺€瑙勫Г閹存劘娴嗗顖ょ幢macro-F1 閸欏秷鈧奔绮?0.4948 闂勫秴鍩?0.4279閵嗗倹娅橀柅姘辩敾鐠侇厼鐨稉鈧禍娑崇窗閿?22閵嗕礁褰?21閿涘瞼娲块柆鎾诡嚖閿?54.7%閿涘acro-F1 0.4849閿?

**閻滅増婀佺拠浣瑰祦閺€顖涘瘮娣囨繄鏆€閸濐亙閲滈弶鍐櫢閸嬫矮绗呮稉鈧▎鈩冪川缁€鐚寸吹** 娣囨繄鏆€ `future_action_k63.pt`閵嗗倸鐣犻弰顖氭暜娑撯偓閸︺劌涔忛崣鍐插弳瀵垰鎳℃稉顓濈瑐闁粙鐝敓?V8 娑撴梻娲块柆鎾诡嚖閹躲儰绗夐崡鍥╂畱閸婃瑩鈧绱辨稉銈嗘蒋閸氬氦顔勭紒鍐厴濞屸剝婀侀柅姘崇箖閳ユ粌涔忛崣鍐叉嚒娑擃厺绗夐梽宥勭瑬閻╂挳浜剧拠顖涘Г娑撳秴宕岄垾婵堟畱閺呭楠囬梻銊︻潬閵嗗倸鐣犻崣顖欎簰閹恒儱鍙嗙拠顓㈢叾妫板嫬鎲￠惃鍕瀲閿?閼辨棁鐨熼幒銉ュ經閿涘奔绲捐箛鍛淬€忛梽鎰暰娑撹　鈧粓顣╅崨濞锯偓婵娾偓宀勬姜閸楄櫕妞傞幒褍鍩楅敍灞借嫙閸︺劎婀＄€圭偠顕㈤棅宕囨暏閹村嘲鐤勬灞艰厬缂佈呯敾妤犲矁鐦夐敓?

**閺堫亝澧介敓?瀵板懏绁撮敓?* 閺堫亜浠涢惇鐔风杽鐠囶參鐓堕崥鍫熷灇閵嗕線妫撮惇鑲╁负鐎瑰爼妫撮悳顖涘灗閻劍鍩涢惍鏃傗敀閿涙稒婀弬鏉款杻瑜版洖鍩楅敍娑欐弓濞村鎲氶崓蹇撱仈閸掔増瀵滈柨顔炬畱閻喎鐤勫鎯扮箿閿涙稒婀宀冪槈 V6 閺勵垰鎯侀弴鎹愵潌鏉╁洩绻栨禍娑滎唶瑜版洏鈧倷绗傛潻鏉挎綆娣囨繄鏆€娑撳搫鎮楃紒顓炰紣娴ｆ嚎鈧倹绁寸拠鏇㈡肠閸欘亜婀崘鑽ょ波閸氬孩鐓￠惇瀣╃濞嗏槄绱濈紒鎾寸亯閺冪姾顔戝锝堢閸у洣绻氶悾娆欐嫹?

### 5. 婢跺秶骞囬崨鎴掓姢閿涘牅绮犳い鍦窗閺嶅湱娲拌ぐ鏇礆

```powershell
D:\Anaconda\python.exe SupervisedLearning/future_build.py
D:\Anaconda\python.exe SupervisedLearning/future_train.py --mode first
D:\Anaconda\python.exe SupervisedLearning/future_train.py --mode normal --init SupervisedLearning/future_action/checkpoints/future_action_k63.pt
D:\Anaconda\python.exe SupervisedLearning/future_train.py --mode hard --init SupervisedLearning/future_action/checkpoints/future_action_k63.pt
D:\Anaconda\python.exe SupervisedLearning/future_eval.py
D:\Anaconda\python.exe SupervisedLearning/future_infer.py --pairs SupervisedLearning/future_action/data/pairs_k63.npz --index 0 --json
```

`future_infer.py` 鏉堟挸鍤崝銊ょ稊閵嗕椒绗佺猾缁橆洤閻滃洢鈧浇绶敓?閻╊喗鐖ｇ敮褍鎷伴幐澶婄杽閿?k 閻㈢喐鍨氶敓?`~1.05 s ahead` 鐠囶厺绠熺拠瀛樻閿涙矖driver.py` 娴兼碍瀚嗙紒婵嗗閿?`task=future_action` 閻ㄥ嫭娼堥柌宥忕礉闁灝鍘ら幎濠囶暕閸涘﹥膩閸ㄥ顕ら悽銊ょ艾閸楄櫕妞傞幒褍鍩楅敓?

### 6. 娴溠呭⒖缁便垹绱?

- 閺佺増宓侀敍姝歋upervisedLearning/future_action/data/{manifest.json,k_scan.json,pairs_k63.npz,pairs_k63.csv,events.csv,spot_check.csv,build_checks.json}`
- 閺夊啴鍣搁敍姝歋upervisedLearning/future_action/checkpoints/{future_action_k63.pt,future_action_k63_normal.pt,future_action_k63_hard.pt}`
- 鐠侇厾绮岄弮銉ョ箶閿涙瓪SupervisedLearning/future_action/log/future_train_first_20261212_103322.json`閵嗕梗future_train_normal_20261212_103350.json`閵嗕梗future_train_hard_20261212_103402.json`閵嗕梗hard_pool_20261212_103402.csv`
- 鐠囧嫪鍙婇敍姝歋upervisedLearning/future_action/eval/{summary.json,per_run.csv,per_sample.csv,events.csv,panels.json,panels/*.bmp}`

## 2026-12-12閿濇粏顕㈤棅鍐插瀻閺€顖欐唉閹恒儻绱伴崗鍫熺ゴ閻滅増婀侀幘顓熷Г閿涘苯鍟€閹恒儱澧犻惉缁樺絹閿?

**閿?Coding agent 閻ㄥ嫪鎹㈤崝鈽呯窗** 閻劌鎮撴稉鈧敓?60 缁夋帒鍠呯粵鏍ㄧウ濮ｆ棁绶濇妯款吇閹绢厽濮ゆ稉搴や粵閸氬牊鎸遍幎銉礉閿?Boheng 娑撯偓娴犺棄婀懛顏勭箒閻絻鍓虫稉濠傚讲閻撗冧粵閻ㄥ嫭绁寸拠鏇☆嚛閺勫簺鈧倻顑囨稉鈧潪顔兼礀缁涙柧绗佹稉顏堟６妫版﹫绱板锕€褰搁弬鐟版倻閺勵垰鎯侀幘顓烆嚠閵嗕礁鎻╅柅鐔峰綁閸栨牗妞傞懗钘夋儊閸氼剙鐣弫缈犻嚋閺傜懓鎮滅拠宥冣偓浣烘埂濮濓綁娓剁憰浣芥祮瀵垰澧犳潻妯垮厴閹绘劕澧犳径姘畽閸氼剙鍩岄妴鍌欏▏閻劎骞囬幋鎰綀闁插秴鎷板鍙夋箒瑜版洖鍎?閺冦儱绻旈崡鍐插讲閿?

### 1. 瀹稿弶鐗崇€圭偟娈戦悧鍫熸拱娑撳骸绶熷ù瀣珶閿?

- 瀹歌弓绮犳潻婊咁伂閺嶇鐤?`audio-output`閿涘本婀板▎鈩冾梾閺屻儱娴愮€规艾婀?`545e4d849dc3446b4034df2b5fc79a9696734209`閵嗗倷绮ㄦ惔鎾寸壌閻╊喖缍嶉張澶嬆侀崸妞尖偓浣哥杽閺冭埖绱ㄧ粈鍝勬嫲閹恒儱鍙嗙拠瀛樻閵嗕繏閹恒儱鍙嗙拠瀛樻](https://github.com/epfl-thl2/MLproject2026-FSD-Full-Self-Drifting/blob/545e4d849dc3446b4034df2b5fc79a9696734209/AudioOutput_Integration.md) 璺?[鐠囶參鐓跺Ο鈥虫健](https://github.com/epfl-thl2/MLproject2026-FSD-Full-Self-Drifting/blob/545e4d849dc3446b4034df2b5fc79a9696734209/audio_output.py) 璺?[濞撳憡鍨欏鏃傘仛](https://github.com/epfl-thl2/MLproject2026-FSD-Full-Self-Drifting/blob/545e4d849dc3446b4034df2b5fc79a9696734209/in_game_audio_demo.py)
- **楠炲啿褰撮悩鑸碘偓渚婃嫹?* 缂佸嫬鎲抽幎銉ユ啞閿?macOS 鐎圭偤妾幒銉ュ弳濞撳憡鍨欓妴鍌濐嚉閹绘劒姘︽潻妯虹杽閻滈绨?Windows PowerShell/System.Speech 閸氬海顏敍灞炬瀮濡楋絾鐖ｆ稉鍝勭窡 Windows 鐎圭偞婧€妤犲矁鐦夐妴鍌涙拱閸︾増顒濋崜宥囨暏閻欘剛鐝涢懘姘拱閻㈢喐鍨氭潻鍥閿?WAV閿涘苯褰х拠浣规閸楁洖鎶氶崚浼寸叾妫版垶鏋冩禒鎯扮箹閺夈倧鎷烽敓钘夌窞閸欘垳鏁ら敓?
- **閹稿洣鎶ゆ稉搴㈡尡閺€鎾呮嫹?* 姒涙顓?baseline 鐎电绻涚紒顓犳祲閿?mask 閸樺鍣搁敍灞炬煙閸氭垵褰夐崠鏍ㄦ閺傛媽顕Ч鍌氬讲閺囨寧宕插锝呮躬閹绢厾娈戦惌顓☆嚔閿?閿?7閿?3 閸掑棗鍩嗙€电懓绨?Accelerate閵嗕箑urn right閵嗕箑urn left閵嗗倽瀚㈡导鐘插弳缁鍩嗙槐銏犵穿閿涘矂娓剁憰浣告倱閺冩湹绱?checkpoint 閿?`class_masks`閵嗗倻绮嶉崨妯款潎鐎电喎鍩岄敓?9 濞嗏€冲枀閿?缁夋帪绱卞〒鍛婂灆閸忋儱褰涙妯款吇鐠囬攱鐪?15 Hz閿涘本绁寸拠鏇炵安閹稿妞傞梻瀛樺煈閹躲儱鎲＄€圭偤妾０鎴犲芳閿?
- **瀹稿弶婀侀懕姘値閸樼喎鐎烽敓?* 濡€虫健閸愬懎鍑＄€圭偟骞?`StatefulSpeechMapper`閵嗕胶菙鐎规碍妞傞敓?`debounce` 閿?full/short 娑撱倕顨滅拠宥堛€冮敍灞炬）韫囨娲栭弨鎯у讲瀵偓閸氼垽绱辫ぐ鎾冲濞撳憡鍨欏鏃傘仛閸氼垰濮╅弮鏈电矝娴ｈ法鏁?baseline閿涘瓔LI 濞屸剝婀侀弳鎾苟 `--policy`閵嗗倸鍘涘В鏃囩窛瀹稿弶婀侀崢鐔风€烽敍宀嬫嫹鐠併倖婀侀弨鍓佹抄閸氬骸鍟€閹跺﹦鐡ラ悾銉┾偓澶嬪閹恒儱鍩岀€圭偞妞傞崗銉ュ經閿?
- **濡€崇€烽崚鍡椾紣閿?* 閸掑棙鏁妯款吇鐠囪褰囬崡铏妞归箖鈹掗敓?`bc_model_v8.pt`閿涙稒婀伴崷浼搭浕鏉烆喖澧犻惉缁樻綀閿?`future_action_k63.pt` 鏉堟挸鍤敓?1.055 缁夋帒鎮楅惃鍕З娴ｆ嚎鈧倸鍨庨崚顐ｇ垼閿?`current` 閿?`ahead`閿涘苯鐤勯弮鍫曨暕閸涘﹦鏁?閳ユ窡eft turn ahead閿?缁涘妲戠涵顔跨槤鐠囶厹鈧倸甯敓?stateful 鐠囧秷銆冮柌灞炬箒 閳ユ藩traighten up閳ユ績鈧窚eep turning left閳ユ繐绱濋惄瀛樺复閻劋绨張顏呮降閸斻劋缍旈崣顖濆厴鐠佲晝甯虹€规儼顕ゆ禒銉よ礋鐟曚胶鐝涢崡铏惙娴ｆ嚎鈧倹鏌婄拋顓犵矊缂佹挻鐏夋稉宥夋▎婵夌偞婀版潪顔夸粓鐠嬪喛鎷?

### 2. 濞村鐦い鍝勭碍閸欏﹪鈧俺绻冮弶鈥叉

1. **閻欘剛鐝涘Λ鈧崙鐚存嫹?* 閸︺劌宕熼悪顒傛窗瑜版洖鍘犻敓?`audio-output` 楠炶埖鐗崇€佃褰佹禍銈忕幢娑撳鍨崨鎴掓姢娴犲骸鎯?`audio_output.py` 閻ㄥ嫪绮ㄦ惔鎾寸壌閻╊喖缍嶉幍褑顢戦妴鍌炩偓澶屾暏鐎瑰顥婃禍鍡氼嚉妞ゅ湱娲版笟婵婄閿?Python閵嗗倽顔囬敓?OS閵嗕赋ython閵嗕浇顕㈤棅鍐叉倳缁夎埇鈧浇顕㈤柅鐔粹偓浣界翻閸戦缚顔曟径鍥モ偓浣鼓侀崹瀣惐鐢被鈧净ac 鐠佹澘缍?`say`閿涘indows 鐠佹澘缍?PowerShell 娑撳骸褰查悽銊ф畱閼昏精顕㈢拠顓㈢叾閿?
2. **閸忓牊绁撮弰鐘茬殸閿涘苯鍟€瀵偓婢逛即鐓堕敓?* 鏉╂劘顢戞稉瀣煙閼奉亝绁撮敍娑欏瘻妞ゅ搫绨拠鏇炴儔 1/17/33閿涘矁顔囨稉瀣儔閸掓壆娈戦崢鐔荤樈楠炶埖顥呴弻銉ヤ箯閸欒櫕鐥呴張澶夌鞍閹?閿?閿熸枻鎷风€甸€涚濞堝灚瀵旂紒顓炰箯鏉烆剨绱漛aseline 鎼存柨褰ч幓鎰唉妫ｆ牗顐奸崣妯哄閵嗗倸鍟€鐠囨洍鈧粌涔忛埆鎺戝礁閳帒涔忛垾婵堟畱閻參妫块梾鏂跨碍閸掓绱濋崠鍝勫瀻鐠囬攱鐪扮悮顐ｆ禌閹诡澀绗岀€圭偤妾崥顒€鍩岄崡濠傚綖閵嗗倿鈧俺绻冮弶鈥叉閺勵垰濮╂担婊勬Ё鐏忓嫬鍙忛柈銊︻劀绾喓鈧焦绁寸拠鏇炵暚閹存劕鎮楅弮鐘崇暙閿?TTS 鏉╂稓鈻奸敍娑欑梾閺堝鐓舵０鎴ｎ啎婢跺洨娈戞潻鎰攽閸欘亝鐖ｆ稉娲偓鏄忕帆濞村鐦敓?
3. **婢跺秶骞囬崢鐔兼６妫版﹫鎷?* 閸忓牏鏁ゆ妯款吇 V8閵嗕攻aseline 閸欏﹤褰ч敓?mGBA 濠曟梻銇氭潻鎰攽閼峰啿鐨?60 缁夋帪绱濋崷銊ユ倱娑撯偓濞堝灚妫╄箛妤呭櫡娣囨繄鏆€閹镐胶鐢婚崥灞芥倻閵嗕胶鐓弳鍌氬冀閸氭垳绗岄惇鐔风杽閹广垹鎮滈妴鍌︽嫹娣囨繄甯虹€规湹绻氶張澶嬪瘻闁款喗甯堕崚鑸垫綀閵嗗倸鐤勫ù瀣枀閿?Hz閵嗕礁濮╂担婊冨綁閸栨牗顐奸弫鑸偓浣筋嚞濮瑰倷绗岄崣鏍ㄧХ濞嗏剝鏆熼敍娑樻倱濮濄儱缍嶉崚鍓侀兇缂佺喖鐓舵０鎴濊嫙閺嶅洩顔囬弬鐟版倻鐠囧秴鎯夐崗銊ｂ偓浣告儔娑撯偓閸楀鈧礁鐣崗銊︾梾閸氼剙鍩屾稉澶岊潚缂佹挻鐏夐妴鍌涚埗閹村繒鏁鹃棃銏犳嫲瑜版洟鐓堕悽銊ユ倱娑撯偓閺冨爼妫块崺鍝勫櫙鐎靛綊缍堥敓?
4. **鐎电懓鎮撴稉鈧潏鎾冲弳閿?A/B閿?* 閸ュ搫鐣鹃惄绋挎倱閻ㄥ嫭妞傞梻娣偓浣稿З娴ｆ粌绨崚妞尖偓渚€鐓堕懝鎻掓嫲鐠囶參鈧噦绱濋崚鍡楀焼閸ョ偞鏂?baseline閵嗕够tateful閿涘牆鍘涢悽銊╃帛閿?0.35 缁夋帪绱氶崣濠勬祲閿?stateful 闁板秶鐤嗘稉瀣畱閻叀鐦濈悰顭掔礉閿?dry-run 閸愬秷鐦崥顑锯偓鍌濆濠曞繑甯€閻厼闆嗛敍灞芥躬瀵偓閸欐垵缍嶉崓蹇涱杺婢舵牗鐦敓?0.20 缁夋帒鑻熺拋鏉跨秿娴狅絼鐜妴鍌炩偓澶婄暰閸氬海鏁ら崣锔跨濞堥潧缍嶉崓蹇ユ嫹鐠併們鈧倹鐦潏鍐╃础閹哄娈戦惇鐔风杽閹广垹鎮滈敍宀勪缉閸忓秵濡搁垾婊勫絹缁€鍝勫弿闂堟瑩鐓堕垾婵婎嚖缁犳鍨氶弨纭呯箻閿?
5. **閹恒儵顩绘潪顔煎閻粯膩閸ㄥ鎷?* 閸忓牏鏁ら張顒€婀村鍙夋箒 `run_09/10` 鏉╃偟鐢荤敮褏鏁撻幋鎰斧閺冨爼妫挎い鍝勭碍閻ㄥ嫰顣╅崨濠冪ウ閿涙稒膩閸ㄥ褰ч崝鐘烘祰娑撯偓濞嗏槄绱濋敓?checkpoint 鐟欙絿鐖滈獮璺虹敨娑撳﹥绨敮褋鈧焦妞傞梻娣偓浣烘窗閺嶅洤鎶氭稉搴ょ箖閺堢喐妞傞梻娣偓鍌氬瀻瀵偓鏉╂劘顢戦崡铏娑撳酣顣╅崨濠佽⒈娑擃亝膩瀵繈鈧倻娲伴弽鍥箖閺堢喆鈧線顣╁ù瀣潶閺傜増鏌熼崥鎴濆絿娴狅絾鍨ㄧ捄鐔婚嚋娑撱垹銇戦弮璁圭礉閹俱倝鏀㈤張顏呮尡妫板嫬鎲￠妴鍌炵崣鐠囦礁鎮楅崘宥嗗Ω缁涙牜鏆愰妴浣界槤鐞涖劋绗屽Ο鈥崇€烽弶銉︾爱娴ｆ粈璐熺€圭偞妞傞崗銉ュ經閸欏倹鏆熼妴鍌涙啔閸嶅繐銇旀稉搴ゅ殰鐎规矮绠熼棅瀹犲閸欘垳瀚粩瀣崣閺€璁规嫹?
6. **娴溿倕娲栫拠浣瑰祦閸滃奔绔存い鍨惙娴ｆ粌宕遍敓?* 缂佹瑥鍤?Mac 閿?Windows 閻ㄥ嫯绻嶇悰宀€娲拌ぐ鏇樷偓浣烘埂鐎圭偞澧界悰灞芥嚒娴犮們鈧礁顩ф担鏇⑩偓澶庮嚔闂婄偨鈧礁婀崫顏堝櫡閸旂姾娴?Lua閵嗕礁顩ф担鏇炵磻閿?缂佹挻娼ぐ鏇炲煑閵嗕焦顒滅敮鍛婃鐠囥儳婀呴敓?閸氼剙鍩屾禒鈧稊鍫涒偓鍌涚槨娑擃亜閽╅崣鏉垮瀻閸掝偄锝為垾婊勬拱閺堟椽鈧俺绻?/ 缂佸嫬鎲抽幎銉ユ啞 / 閺堫亝绁撮垾婵勨偓鍌炴 60 缁夋帡鍘ょ€佃妫╄箛妞尖偓浣洪兇缂佺喖鐓舵０鎴欌偓浣圭湽閹槒銆冮敍灞间簰閸欏﹣绔存稉顏呭焻閺傤厽顢嶆笟瀣╃瑢娑撯偓娑擃亝顒滅涵顔藉絹閸撳秵鎸遍幎銉︻攳娓氬娈戦弮鍫曟？閹寸鎷?

### 3. Coding agent 閸欘垳娲块幒銉ゅ▏閻劎娈戦崗銉ュ經

娴犮儰绗呴弰顖氭祼鐎规碍褰佹禍銈呭嚒閺堝娈戦崨鎴掓姢閵嗗倸鍘涢幍褑顢戦懛顏呯ゴ閿涘苯鍟€閸︺劋姘︽禍鎺戠础濡楀矂娼扮拠鏇炴儔閵嗗倸鐤勯敓?Python 閸氼垰濮╅崳銊ュ讲閹稿骞嗘晶鍐╂禌閹?閿?閿?

```text
python audio_output.py --self-test
python -c "from audio_output import available_voices; print(available_voices())"
python audio_output.py --self-test --speak --wait-for-speech --voice auto --rate 220
python audio_output.py --lifecycle-test --rate 220
python in_game_audio_demo.py --self-test
python in_game_audio_demo.py --duration 60 --voice auto --rate 220
```

**閸ョ偞鏂侀崜宥嗩梾閺屻儲妫╄箛妤佺壐瀵骏鎷?* 濞撳憡鍨欏鏃傘仛閿?`type=decision`閿涙矖--replay-log` 閿?`--evaluate-log` 閻ㄥ嫬濮炴潪钘夋珤鐠囪褰?`type=control_step`閵嗗倽瀚㈡潏鎾冲弳閺勵垱绱ㄧ粈鐑樻）韫囨绱濋悽鐔稿灇濞插墽鏁撻弬鍥︽ `replay_control_steps.jsonl`閿涘本瀵滈崢鐔笺€庢惔蹇斿鐠愭繂鍠呯粵鏍攽閿?`wall_time` 閿?`predicted_mask` 楠炴儼顔曠純顔碱嚠閿?type閿涘奔绻氶悾娆忓斧閺冦儱绻旀稉搴ゎ攽閸欐灚鈧倹顥呴弻銉ュ斧閸愬磭鐡ラ弫鑸偓浣芥祮閹广垺鏆熼妴浣规箒閿?mask 閺佽埇鈧焦妞傞梻纾嬫硶鎼达讣绱濋柆鍨帳閸ョ偞鏂侀崚鎵敄閺傚洣娆㈤妴鍌氬閻崵顬囩痪鎸庣ウ娴犮儲绨敮褍妯?59.7275 閺嬪嫰鈧姳浜掔粔鎺曨吀閻ㄥ嫬娲栭弨鐐闂傝揪绱濋獮鑸垫绾喗鐖ｆ稉鐑樐侀幏鐔锋珤閺冨爼妫块敓?

```text
python audio_output.py --evaluate-log replay_control_steps.jsonl
python audio_output.py --replay-log replay_control_steps.jsonl --policy baseline --limit-seconds 60 --dry-run
python audio_output.py --replay-log replay_control_steps.jsonl --policy stateful --debounce 0.35 --vocabulary full --limit-seconds 60 --dry-run
python audio_output.py --replay-log replay_control_steps.jsonl --policy stateful --debounce 0.35 --vocabulary short --limit-seconds 60 --dry-run
```

閸樼粯甯€ `--dry-run` 楠炶泛娴愮€规氨娴夐崥宀€娈?`--voice auto --rate 220` 閸嬫矮绗佹稉顏呮箒婢规澘娲栭弨淇扁偓鍌氱杽閺冭泛鍙嗛崣锝呮儙閸斻劌鎮楅幐澶岀矒缁旑垱褰佺粈鍝勬躬 mGBA 閸旂姾娴囩拠銉︻偧閻㈢喐鍨氶惃鍕涧閿?Lua閵嗗倸鐨㈢€圭偞绁村妤€鍩岄惃鍕徔娴ｆ挻鎼锋担婊喫夋潻娑欐惙娴ｆ粌宕遍敓?

### 4. 濮ｆ棁绶濇稉搴″絿閿?

| 閹稿洦鐖?| 閸氬奔绔撮弮鍫曟？缁愭娈戠紒鐔活吀閺傝纭?|
|---|---|
| 閹绢厽濮ょ拹鐔稿 | 閸愬磭鐡ラ敓?缁夋帇鈧礁鐤勯梽鍛煀閸氼垰濮╅惌顓☆嚔/閸掑棝鎸撻妴浣哥暚閺佸瓨鏌熼崥鎴ｇ槤閺佸府绱辩拠閿嬬湴閺佹澘宕熼崚妤嬬礉`announce() == True` 娴犲懍鍞悰銊ュ嚒閹绘劒姘﹂敓?|
| 娑擃厽鏌囨禒锝勭幆 | 鐞氼偂鑵戦弬顓濈瑬閺傜懓鎮滅拠宥嗘弓閸氼剙鍙忛惃鍕蒋閿?/ 瀹告彃绱戞慨瀣畱閺傜懓鎮滈幓鎰仛閺佸府绱遍幓鎰閸欐牗绉烽惃鍕箖閺冭埖鏌熼崥鎴濆綗婢舵牜绮虹拋甯嫹?|
| 閸忋儱闆嗛幓鎰仛閺佸牊鐏?| 鐎佃婀侀惇鐔舵眽閸斻劋缍旈弽鍥╊劮閻ㄥ嫬娲栭弨鎾呯礉閹稿婀＄€圭偛涔忛崣鍐插弳瀵垯绨ㄦ禒鎯邦吀閳ユ粏娴嗛崥鎴濆瀹告彃鎯夊〒鍛劀绾喗鏌熼崥鎴斺偓婵囨殶 / 閸欘垵鐦庨崚鍡曠皑娴犺埖鏆熼敍宀勨偓鎰煙閸氭垶濮ら崨濞库偓鍌氬綗閹躲儳娲跨悰灞炬鐎圭偤妾拠顖涙尡濞嗏剝鏆?閸掑棝鎸撻妴鍌涚梾閺堝婀￠崐鑲╂畱濞撳憡鍨欏鏃傘仛閸欘亣鐦庨幘顓熸杹鐠愩劑鍣洪敓?|
| 瀵ゆ儼绻滄稉搴″讲閻劍褰侀崜宥夊櫤 | 鐠佹澘缍嶅Ο鈥崇€锋潏鎾冲毉閵嗕浇浠涢崥鍫嫹鐠併們鈧焦鎸遍弨鎹愵嚞濮瑰倶鈧礁鐤勯梽鍛絺婢硅埇鈧焦鏌熼崥鎴ｇ槤缂佹挻娼稉搴ｆ埂鐎圭偛鍙嗗顖涙閸掍紮绱遍幎銉ユ啞鐠囬攱鐪伴懛鍐插絺閿?P50/P95閿涘奔浜掗崣濠傚弳瀵垱妞傞崚璇插櫤閺傜懓鎮滅拠宥囩波閺夌喓娈戦幓鎰闁插繈鈧倻鏁ら棅鎶筋暥閸ョ偟骞嗛幋鏍ф倱濮濄儱缍嶉棅铏壋鐎圭偛鐤勯梽鍛絺婢瑰府鎷?|

**閺堫剝鐤嗛崘宕囩摜鐟欏嫬鍨敓?* 瀹革箑褰搁弰鐘茬殸濮濓綇鎷烽弰顖氬閹绘劑鈧倽浠涢崥鍫濇倵閼汇儲鏌熼崥鎴ｇ槤閹搭亝鏌囬崙蹇撶毌閵嗕椒绗栭崗銉ラ泦閸撳秴鎯夊〒鍛畱瀹革箑褰告禍瀣╂閺佹澘娼庨張顏冪瑓闂勫稄绱濇穱婵堟殌閼辨艾鎮庨弬瑙勵攳鏉╂稑鍙嗙€圭偞妞傞懕鏃囩殶閵嗗倽瀚㈤弴鏉戠暔闂堟瑥宓堝蹇撻泦閿涘苯鍨崙鍝勫櫤鐏忔垵鍤戝▎鈩冨焻閺傤厹鈧焦绱￠幒澶婂殤娑擃亜闆嗛崣濠傤嚠鎼存梹妞傞梻瀛樺煈閿涘苯鍟€鐠嬪啯鏆ｇ粙鍐茬暰閺冨爼妫块幋鏍級閻厽褰佺粈楦跨槤閵嗕繅indows 鐎圭偞婧€閹绢厽鏂侀妴浣稿閻槒顕㈤棅鍐叉礀閺€鎯ф嫲 A/B 閺佹澘鐡ч張顒冨Ν閸у洣璐熷鍛ゴ閿?

## 2026-12-12閿濇粏顕㈤棅瀹犲Ν婵傚繒顬囩痪鍨嚠閻撗傜瑢鏉烆剙鎮滄导妯哄帥 gate

**閻樿埖鈧緤绱?* 瀹歌尙鏁?Boheng 閿?60 閿?baseline 閺冦儱绻旂€瑰本鍨氱粋鑽ゅ殠鐠囧﹥鏌囬敓?A/B閿涙稑鍑＄€圭偟骞囬崣顖氱杽閺冭埖绁寸拠鏇犳畱 `priority` 缁涙牜鏆愰敍宀€鐡戝鍛杽閺堝搫寮芥＃鍫涒偓鍌涙弓閺傛澘顤冨〒鍛婂灆瑜版洖鍩楅敍娑欐拱閺堢儤婀敓?mGBA 鐎圭偞婧€鐠囶參鐓堕崶鐐存杹閿涘苯褰ч崑姘啊閼存碍婀伴懛顏呯ゴ閸滃苯鎮庨幋鎰皑娴犺泛宕熷ù瀣舵嫹?

### 1. 鐠囧﹥鏌囬敍姘炬嫹鐎圭偞妲搁幐鍥︽姢闂傛挳娈ф径顏嗙叚

閺冦儱绻?`audio_eval/20261212_baseline_60s/events.jsonl`閿涘湯HA256 `30da566e閿?a1252`閿涘绱?

- 1,370 濞嗏€冲枀缁涙牭绱濈€圭偤妾?106.9 缁夋帪绱濋敓?**12.8 閿?閿?*閿涙盯顣╁ù瀣З娴ｆ粌褰夐敓?**362 濞嗏槄绱?.4 閿?缁夋帪绱?*閿?
- baseline 閹绢厼鍤?**363 閺夈倧鎷烽敓鏂ゆ嫹?*閿涘瞼瀹?**203.7 閿?閸掑棝鎸?*閿涙稖顕Ч鍌炴？闂呮柧鑵戞担宥嗘殶 **0.140 閿?*閿?
- **350/362 濞嗭繝妫块梾鏂跨毈閿?1.5 閿?*閿涘矁鈧苯鐤勫ù瀣暚閺佸鐓拠顓犲 **1.62閿?.95 閿?*閿涘潚ull 鐠囧秷銆冮敍澶涚礉short 鐠囧秷銆冮敓?**1.30閿?.62 閿?*閿?
- 閸ョ姵顒?baseline 婢堆冾樋閺佺増鏌熼崥鎴ｇ槤娴兼俺顫︽稉瀣╃閺夆剝娴涢幑顫幢閻劍鍩涢崥顒€鍩岄惃鍕ㄢ偓婊嗙箷鐞涘备鈧繃娼甸懛顏呯€姗€顣堕幓鎰仛娑擃厾娈戠亸鎴﹀櫤鐎瑰本鏆ｉ悧鍥唽閿?

### 2. 瀹告彃鐤勯悳鎵畱娑撱倓閲滈弨鐟板З

1. **`in_game_audio_demo.py` 閺堫剙婀寸悰銉ょ**閿涘牆娴愮€规碍褰侀敓?`545e4d8` 娑斿顦婚惃鍕拱閸︾増鏁奸崝顭掔礉鐞涖儰绔?`audio_eval/audio_branch_local.patch`閿涘绱?
   - `--state`閿涙俺绻涢幒銉ユ倵閼奉亜濮?`emu:loadStateFile` 娑撯偓濞嗏槄绱濇禒宥勭瑝濞夈劌鍙嗛幐澶愭暛閵嗕椒绗?STEP閵嗕椒绗?RELEASE閿?
   - `--policy {baseline,stateful,priority}`閵嗕梗--debounce`閵嗕梗--vocabulary`閿?
   - `priority` gate閿涙俺娴嗛崥鎴犵彌閸楄櫕鎸遍敍娑㈡姜鏉烆剙鎮滈崷銊ㄦ祮閸氭垵鎮楅棃娆撶帛 0.5 缁夋帇鈧椒绗栫捄婵呯瑐濞嗭繝娼潪顒€鎮滈懛鍐茬毌 1 缁夋帪绱遍崥灞肩閺傜懓鎮?1 缁夋帒鍞存稉宥夊櫢婢跺稄绱辩拠顓㈢叾閺堫亞绮ㄩ弶鐔告閺夈儳鏁搁弬鐟版倻閸忓牊甯撻梼鐕傜礉鐡掑懓绻?0.9 缁夋帟绻冮張鐔粹偓鍌氬棘閿?`--min-gap/--straight-hold/--same-lock/--phrase-seconds/--queue-expiry`閿?
2. **`SupervisedLearning/audio_policy_eval.py`**閿涙俺顕伴敓?`events.jsonl`閿涘瞼顬囩痪鍧楀櫢閿?baseline/stateful閿涘苯鍟€閿?drop/queue/priority gate閿涘本瀵滈惇鐔舵眽 `player_mask` 缂佺喕顓稿锕€褰搁崗銉ラ泦鐟曞棛娲婇妴浣烘纯鐞涘矁顕ら幘顓炴嫲閹搭亝鏌囬敓?

### 3. 閸氬奔绔撮敓?60 缁夋帗妫╄箛妤冩畱缁傝崵鍤?A/B

閻喎鐤勯崗銉ラ泦娴滃娆?45 娑擃亷绱欓惇鐔舵眽 A閳帒涔?閸欑绱氶妴淇檋its` 閸欙絽绶為敍姘劀绾喗鏌熼崥鎴ｇ槤韫囧懘銆忛崷銊ュ弳瀵垰澧犲鈧慨瀣ㄢ偓浣告躬閸忋儱闆嗛崜宥嗘尡鐎瑰矉绱濇稉鏃€鐥呴張澶庮潶娑撳绔撮弶鈩冨焻閺傤叏绱辩粣妤€褰涙稉鍝勫弳瀵垰澧?2.5 缁夋帪鎷?

| 缁涙牜鏆?| 閹绢厽濮ら敓?| 閺傜懓鎮滈幘顓熷Г | 閺傜懓鎮?閸掑棝鎸?| 娴兼壆鐣婚幋顏呮焽 | 闂傛挳娈ф稉顓濈秴閿?| <1.5s | 鐎瑰本鏆ｉ崨鎴掕厬/45 | 閻╃顢戠拠顖涙尡 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| baseline raw | 363 | 248 | 139.2 | 355 | 0.140s | 350/362 | 0/45 | 36閿?0.2/min閿?|
| stateful 0.35 full | 52 | 40 | 22.4 | 34 | 1.502s | 25/51 | 5/45 | 2閿?.1/min閿?|
| stateful 0.75 full | 26 | 20 | 11.2 | 13 | 1.634s | 12/25 | 2/45 | 0 |
| baseline + queue_dir 1.5 | 32 | 28 | 15.7 | 0 | 3.200s | 0/31 | 8/45 | 2閿?.1/min閿?|
| **priority hold0.5 lock1.0 gap1.0** | **56** | **53** | **29.7** | **0** | **1.700s** | **0/55** | **14/45** | **5閿?.8/min閿?* |

**缂佹捁顔戦敓?* baseline 閹稿鈧粌鐣弫瀛樻尡鐎瑰备鈧繂褰涘鍕杽闂勫懏妲?**0/45**閿涘苯娲滄稉鍝勫殤娑斿孩鐦￠弶锟犲厴鐞氼偄鎮楃紒顓☆嚞濮瑰倹鍩呴弬顓ㄧ幢priority 閹跺﹥鍩呴弬顓濈矤 355 闂勫秴鍩?0閿涘苯鐣弫鏉戞嚒娑擃厺绮?0 閹绘劕鍩?14/45閿涘瞼娲跨悰宀冾嚖閹绢厺绮?20.2 闂勫秴鍩?2.8 閿?閸掑棝鎸撻妴鍌氱暊娴犲秳绱板蹇斿竴婢堆囧劥閸掑棗鍙嗗顖ょ礉鐠囧瓨妲戞稉瀣╃閻″爼顣敓?V8 瑜版挸澧犻崝銊ょ稊鏉堟挸鍤稉搴ｆ埂鐎圭偛鍙嗗顖滄畱鐎靛綊缍堥敍宀冣偓灞肩瑝閺勵垰宕熺痪顖濐嚔闁噦绱辨潻娆戞殌缂佹瑥澧犻惉缁樐侀敓?妫板嫭绁寸仦鍌樷偓鍌涘瘻閺堫剝鐤嗙憴鍕灟閿涘riority 闁俺绻冮垾婊勫焻閺傤厼鍣虹亸鎴滅瑬鐎瑰本鏆ｉ崨鎴掕厬娑撳秳绗呴梽宥佲偓婵撶礉閸欘垵绻橀崗銉ョ杽閺堥缚浠堢拫鍐挎嫹?

### 4. 娑撳绔村銉︾ゴ鐠囨洩绱欑€圭偞婧€ priority閿?

閸忓牊澧﹀鈧?mGBA/ROM閿涘苯绱戞慨瀣兇缂佺喎缍嶉棅绛圭幢閸涙垝鎶ゆ导姘冲殰閸斻劌濮炴潪钘夋祼鐎规艾鐡ㄥ锝忕礉**娑撳秷顩?*閸愬秵澧滈崝銊ㄦ祰閸忋儱鐡ㄥ锝忔嫹?

```powershell
$PY    = "D:\Anaconda\python.exe"
$REPO  = "E:\exchange-epfl\Machine_Learning\Project2\external\audio-output-test"
$VOICE = "Microsoft Zira Desktop"
$STATE = "E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\mgba_start.state"
$OUT   = Join-Path $REPO "logs\in_game_audio\priority_60s"
Set-Location $REPO
New-Item -ItemType Directory -Force -Path $OUT | Out-Null

& $PY in_game_audio_demo.py `
  --output-dir $OUT `
  --state $STATE `
  --policy priority `
  --min-gap 1.0 `
  --straight-hold 0.5 `
  --same-lock 1.0 `
  --phrase-seconds 1.7 `
  --queue-expiry 0.9 `
  --duration 0 `
  --inference-hz 15 `
  --voice $VOICE `
  --rate 220
```

閻鍩?`Loaded fixed start state` 閸氬骸鍟€瀵偓閿?60 缁夋帟顓搁弮璁圭礉缂佹挻娼潏鎾冲弳 `end`閵嗗倻鍔ч崥搴ｎ瀲缁惧灝顦查弽闈╃窗

```powershell
& $PY "E:\exchange-epfl\Machine_Learning\Project2\SupervisedLearning\audio_policy_eval.py" `
  --events (Join-Path $OUT "events.jsonl") `
  --output (Join-Path $OUT "policy_eval.json")
```

**閸欏秹顩弮鎯邦嚞缂佹瑱绱?* `priority_60s` 閻╊喖缍嶉妴浣哥秿闂婄偨鈧梗summary.json`閵嗕梗policy_eval.json`閿涘奔浜掗崣濠佸瘜鐟欏倹鍔呴崣妤嬬窗閺傜懓鎮滅拠宥嗘Ц閸氾箒绻曟导姘愁潶閹搭亝鏌囬妴浣镐箯閸欒櫕妲搁崥锔藉Г闁挎瑣鈧胶娲跨悰灞炬閺勵垰鎯佹潻姗€顣剁换浣筋嚖閹躲儯鈧胶婀＄€圭偛鍙嗗顖氬閺勵垰鎯侀懗钘夋儔閸掓澘鐣弫瀛樻煙閸氭垯鈧倽瀚?priority 娴犲秵绱″顖ょ礉娑撳绔存潪顔煎晙閿?`min-gap`/`same-lock`閿涘本鍨ㄩ弨鍦暏 `future_action_k63.pt` 閻ㄥ嫰顣╅崨濠冪ウ閿?

**娴溠呭⒖閿?*
- 缁傝崵鍤庨懘姘拱閿涙瓪SupervisedLearning/audio_policy_eval.py`閿涘HA256 `1624a1c3閳ヮ泲b3a5b`
- 閸╄櫣鍤庨弮銉ョ箶閸擃垱婀伴敍姝歋upervisedLearning/audio_eval/20261212_baseline_60s/{events.jsonl,summary.json,speech_events.jsonl}`
- 缁傝崵鍤庣紒鎾寸亯閿涙瓪SupervisedLearning/audio_eval/20261212_baseline_policy_eval.json`
- 鐎圭偞婧€ priority 鐠囧嫬鍨庨敍姝歋upervisedLearning/audio_eval/20261212_priority_60s/actual_policy_eval.json`
- 閺堫剙婀寸悰銉ょ閿涙瓪SupervisedLearning/audio_eval/audio_branch_local.patch`
- 瑜版挸澧?`in_game_audio_demo.py` SHA256 `cbcadbb5閿?f371f`

### 5. 鐎圭偞婧€ priority 妫ｆ牞鐤嗙紒鎾寸亯閿?026-12-12閿?

**鏉╂劘顢戦敓?* 218.3 缁夋帪鎷?,795 濞嗏€冲枀缁涙牓鈧礁鐤勯梽鍛尡閿?109 閺夆槄绱欓弬鐟版倻 91閵嗕竸ccelerate 18閿涘鈧倹鎸遍幎銉╂？闂呮柧鑵戞担宥嗘殶 **1.775 閿?*閿涘本娓堕敓?**1.698 閿?*閿?*0 濞嗭繝妫块敓?<1.5 閿?*閿涙稒瀵?1.7 缁夋帞鐓拠顓濆強缁犳褰ч敓?**4 濞嗏€插閻ｅ本鍩呴弬顓ㄧ礄3.7%閿?*閿涘riority gate 瀹稿弶濡搁垾婊嗩嚛鐠囨繂銇婄€靛棌鈧繈妫舵０妯虹唨閺堫剝袙閸愮鎷?

**娴ｅ棙鏌熼崥鎴炲絹缁€楦垮窛闁插繋绮涢悞鏈电瑝鐡掔绱?*

- 閻喎鐤勯惇鐔舵眽閸忋儱闆嗘禍瀣╂ 102 娑擃亷绱遍幐澶嗏偓婊勵劀绾喗鏌熼崥鎴ｇ槤閸︺劌鍙嗗顖氬瀵偓婵鑻熼幘顓炵暚閳ユ繂褰涘鍕剁礉閸欘亜鎳￠敓?**3/102**閿?
- 91 閺夆剝鏌熼崥鎴炴尡閹躲儰鑵戦敍灞藉涧閿?**31 閿?*娑撳孩娓舵潻鎴犳埂鐎圭偛鍙嗗顖涙煙閸氭垳绔撮懛杈剧幢**18 閿?*閻喎鐤勯崗銉ラ泦閿?2.5 缁夋帒鍞撮崙铏瑰箛娴滃棗寮介弬鐟版倻閹绢厽濮ら敓?
- 鐎佃鐦℃稉顏嗘埂鐎圭偛鍙嗗顖涘閺堚偓鏉╂垹娈戦垾婊勵劀绾喗鏌熼崥鎴斺偓婵婎嚔闂婄绱濋弮鍫曟？瀹割喕鑵戞担宥嗘殶 **閿?.95 閿?*閿涘牆宓嗛獮鍐叉綆閸欘亜婀崗銉ラ泦閸撳秳绗夐敓?1 缁夋帗澧犲鈧崣锝忕礆閿涘矁鈧瞼鐓拠顓犲 1.6閿?.9 缁夋帪绱濋弶銉ょ瑝閸欏﹤婀崗銉ラ泦閸撳秵鎸辩€瑰矉鎷?
- 閻╃顢戠拠顖涙尡閸欘亝婀?**1 濞嗏槄绱?.3 閿?閸掑棝鎸撻敓?*閿涙稒绱″顖欏瘜鐟曚椒绗夐弰顖濐嚖閹绢厼銇婃径姘剧礉閼板本妲?*瀵偓閸欙絽銇婇敓?閺傜懓鎮滄稉宥咁嚠**閿?

**鐠囧﹥鏌囬敓?* 閻滄澘婀悺鍫曨暛瀹歌弓绮犻垾婊嗩嚔闂婂疇濡總蹇娾偓婵婃祮閸掓壋鈧钒8 瑜版挸澧犻崝銊ょ稊鏉堟挸鍤稉搴ｆ埂鐎圭偛鍙嗗顖滄畱閺冨爼妫跨€靛綊缍堥垾婵勨偓淇? 閺勵垰宓嗛弮鑸靛付閸掕埖膩閸ㄥ绱濋張顒冮煩閸︺劌鍙嗗顖氱磻婵鎮楅幍宥囩舶閸戠儤鏌熼崥鎴幢priority gate 閸欘亣鍏橀柆鍨帳閹搭亝鏌囬敍灞肩瑝閼宠姤濡搁幓鎰仛閹绘劕澧犻妴鍌欑瑓娑撯偓鏉烆喖绨查幎濠冩尡閹躲儲绨幑銏″灇 `future_action_k63.pt`閿涘牏瀹?1.055 缁夋帒鎮楅惃鍕З娴ｆ粣绱氶敍灞肩箽閿?priority gate閿涘苯鑻熼懓鍐閿?ahead 濡€崇础閸欘亝鎸卞锕€褰搁妴浣风瑝閿?Accelerate閵嗕繖future_action` 閻ㄥ嫰顩绘潪顕€鐛欑拠浣稿嚒閿?18/63 瀹革箑闆嗛敓?9/40 閸欏啿闆嗙€瑰本鏆ｉ崨鎴掕厬閿涘奔绱敓?V8 閿?12/63閿?/40閿涘苯鈧厧绶遍崗鍫濅粵缁傝崵鍤?ahead 濞翠礁鍟€閹恒儱鐤勯弮璁规嫹?

**閺堫剝鐤嗛懘姘拱閺囧瓨鏌婇敓?* `in_game_audio_demo.py` 閻滄澘婀敓?`policy/debounce/min_gap/...` 閿?`spoken_requests` 閸愭瑥鍙?`summary.json`閿涘苯鑻熼崷銊х波閺夌喐妞傞悽銊︽付缂佸牅绨ㄦ禒璺烘礀閿?`speech_events.jsonl` 閿?outcome/duration閿涙稑缍嬮敓?SHA256 `cbcadbb5閿?f371f`閿?

### 6. Ahead 缁傝崵鍤庣€靛湱鍙庢稉搴ｇ叚閹绘劗銇氱拠宥忕礄2026-12-12閿?

**閻╊喚娈戦敓?* 閸︺劋绗夐崝銊ョ杽閺堣櫣娈戦幆鍛枌娑撳绱濈涵顔款吇 `future_action_k63.pt` 閺勵垰鎯侀敓?V8 瑜版挸澧犻崝銊ょ稊閺囨挳鈧倸鎮庨崑姘尡閹躲儲绨敓?

**閸嬫碍纭堕敓?* 閺傛澘顤?`SupervisedLearning/audio_stream_export.py`閿涘奔绮?`run_09/10` 闁劕鎶氱€电厧鍤弮鍫曟？閺堝绨崘宕囩摜濞翠緤绱卞Ο鈥崇€烽崣顏囶嚢 `frames[i]`閿涘苯顕遍崙鍝勬倱閺冩湹绻氶悾娆戞埂閿?`player_mask` 娓氭稖鐦庨崚鍡愨偓鍌欒⒈濞堝灚绁﹂敓?1,662 濞嗏€冲枀缁涙牭鎷?55 娑擃亞婀℃禍鍝勫弳瀵垬鈧倸缍嬮崜宥嗘綀閿?`bc_model_v8.pt`閿涘苯澧犻惉缁樻綀閿?`future_action_k63.pt`閿涘潣=63閿涘鈧倻鏁ら崥灞肩 `priority` gate 鐎甸€涜⒈閺夆剝绁﹂崑姘鳖瀲閿?A/B閿?

| 閹绢厽濮ら敓?| 閻叀顕㈤弮鍫曟毐 | 閹绢厼鍤?| 閺傜懓鎮?| 閹搭亝鏌?| 鐎瑰本鏆ｉ崨鎴掕厬/155 | 閸欏秵鏌熼敓?| 閻╃顢戠拠顖涙尡 |
|---|---:|---:|---:|---:|---:|---:|---:|
| V8 瑜版挸澧?| 1.7s | 92 | 90 | 0 | 28 | 80 | 3 |
| Ahead k63 | 1.7s | 89 | 85 | 0 | 24 | 63 | 1 |
| V8 瑜版挸澧?| 1.5s | 103 | 102 | 0 | 37 | 91 | 2 |
| **Ahead k63** | **1.5s** | **100** | **97** | **0** | **44** | **77** | **1** |
| V8 瑜版挸澧?| 1.3s | 117 | 115 | 0 | 54 | 100 | 3 |
| Ahead k63 | 1.3s | 112 | 108 | 0 | 62 | 89 | 1 |

**缂佹捁顔戦敓?* 閻劌鐣敓?閳ユ翻urn left ahead閿?鏉╂瑧琚?1.7 缁夋帞鐓拠顓熸閿涘畮head 楠炴湹绗夐懗鑺ュ絹妤傛ǚ鈧粍鎸辩€瑰苯鍟€閸忋儱闆嗛垾婵堟畱閸涙垝鑵戦敍娑楃稻閹跺﹥褰佺粈铏圭級閿?**閳ユ窡eft閿?閳ユ珐ight閿?*閵嗕焦瀵?**1.5 閿?* 鐠佲槄绱漚head 閻ㄥ嫬鐣弫鏉戞嚒閿?**44/155**閿涘矂鐝敓?V8 瑜版挸澧犻敓?**37/155**閿涘苯鎮撻弮璺哄冀閺傜懓鎮滈敓?91 闂勫秴鍩?77閵嗕胶娲跨悰宀冾嚖閹绢厺绮?2 闂勫秴鍩?1閿?.3 缁夋帗娲块惌顓熸 ahead 娑旂喐娲挎總鏂ょ礉娴ｅ棗鐤勯梽鍛叚鐠囧秷鈧妞傞敓?1.42閿?.54 缁夋帪绱濋崶鐘愁劃妫ｆ牞鐤嗛敓?**1.5 閿?+ 閳ユ窡eft閿?閳ユ珐ight閿?*閿涘奔绗夐敓?Accelerate閵嗗倸顦查敓?1.5 缁夋帟顢戦弮鍓佺舶 `audio_policy_eval.py` 閿?`--full-seconds 1.5`閿?

**瀹告彃鐤勯悳甯窗** `in_game_audio_demo.py` 閺傛澘顤?`--ahead-checkpoint`閵嗗倹瀵氱€规艾鎮楀Ο鈥崇€烽幑銏″灇閸撳秶鐏弶鍐櫢閿涘本褰佺粈楦跨槤閼奉亜濮╅崣妯硅礋閻叀鐦?閳ユ窡eft閿?閳ユ珐ight閳ユ繐绱橝 娑撳秵鎸遍敍澶涚礉`--phrase-seconds` 姒涙顓?1.5閿涙稐绮涙担璺ㄦ暏閸氬奔绔撮敓?priority gate閵嗗倸缍嬮崜宥堝壖閿?SHA256 `cbcadbb5閿?f371f`閿涘矁藟娑撲礁鍑￠弴瀛樻煀閿?

### 7. 娑撳绔存潪顔肩杽閺堢儤绁寸拠鏇礄ahead + short閿?

閹垫挸绱?mGBA/ROM 楠炶泛绱戞慨瀣秿闂婄绱濋崨鎴掓姢娴兼俺鍤滈崝銊ュ鏉炶棄鐡ㄥ锝忕窗

```powershell
$PY    = "D:\Anaconda\python.exe"
$REPO  = "E:\exchange-epfl\Machine_Learning\Project2\external\audio-output-test"
$VOICE = "Microsoft Zira Desktop"
$STATE = "E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\mgba_start.state"
$AHEAD = "E:\exchange-epfl\Machine_Learning\Project2\SupervisedLearning\future_action\checkpoints\future_action_k63.pt"
$OUT   = Join-Path $REPO "logs\in_game_audio\ahead_60s"
Set-Location $REPO
New-Item -ItemType Directory -Force -Path $OUT | Out-Null

& $PY in_game_audio_demo.py `
  --output-dir $OUT `
  --state $STATE `
  --ahead-checkpoint $AHEAD `
  --policy priority `
  --min-gap 1.0 `
  --straight-hold 0.5 `
  --same-lock 1.0 `
  --phrase-seconds 1.5 `
  --queue-expiry 0.9 `
  --duration 0 `
  --inference-hz 15 `
  --voice $VOICE `
  --rate 220
```

閻鍩?`Loaded fixed start state` 閸氬氦绐?60 缁夋帪绱濇潏鎾冲弳 `end`閵嗗倻鍔ч崥搴℃倱閺冩儼鐦庣€圭偤妾幘顓熷Г娑撳孩膩閹风喓鐡ラ悾銉窗

```powershell
& $PY "E:\exchange-epfl\Machine_Learning\Project2\SupervisedLearning\audio_policy_eval.py" `
  --events (Join-Path $OUT "events.jsonl") `
  --speech-events (Join-Path $OUT "speech_events.jsonl") `
  --output (Join-Path $OUT "policy_eval.json")
```

**閿?`priority_60s` 鐎佃鐦惇瀣剁窗** 瀹稿弶鎸遍弬鐟版倻鐠囧秵妲搁崥锔跨矝閻掕泛鐣弫娣偓浣哥暚閺佹潙鎳℃稉顓熸Ц閸氾缚绮?3/102 閺勫孩妯夋稉濠傚磳閵嗕礁寮介弬鐟版倻閸滃瞼娲跨悰宀冾嚖閹绢厽妲搁崥锔界梾閺堝浼撻崠鏍モ偓浣稿涧閿?Left/Right 閸氬孩妲搁崥锔芥纯鐎硅妲楅崥顒佺閿?*娴溠呭⒖閿?* `SupervisedLearning/audio_eval/{current_run0910,ahead_run0910}` 閸欏﹤鎮囬敓?`policy_eval.json`閿涙矖audio_stream_export.py` SHA256 `bb45473a閳ヮ泬d38e06`閿?

### 8. 瀵ゆ儼绻滈崜宥囩伄妞归箖鈹掔€圭偤鐛欓敓?026-12-12閿?

**閻╊喚娈戦敓?* 閻劍鍩涚憴鍌氱檪閿?ahead 鐠囶參鐓跺ù瀣槸娑擃厾绮＄敮鍛婃寬婢ф瑥宕卞浼欑礉閸忓牓鐛欑拠浣风娑擃亝娓剁亸蹇涙４閻滎垰浜ｇ拋鎾呯窗閹跺﹤澧犻惉缁樐侀崹瀣躬 t 閺冭泛鍩㈡０鍕ゴ閿?t+k 閸斻劋缍旈幒鎺楁Е閿涘瞼鐡戝Ο鈩冨珯閸ｃ劌鍩屾潏鍓ф窗閺嶅洤鎶氶崘宥嗗⒔鐞涘矉绱盫8 閸欘亣绀嬬拹锝夋Е閸掓锝為崗鍛閿?warmup 閸滃矂妲﹂崚妞捐礋缁岀儤妞傞敓?fallback閵嗗倽绻栭弽宄板讲閸掋倖鏌囬垾婊冩鏉╃喎鎮楅惃鍕閻濮╂担婧锯偓婵囨拱闊偉鍏橀崥锕€鐣幋鎰鐏炩偓閿涘矁鈧奔绗夐弰顖涘Ω閺堫亝娼甸崝銊ょ稊缁斿宓嗚ぐ鎾崇秼閸撳秵甯堕崚璁规嫹?

**鐎圭偟骞囬敓?* `SupervisedLearning/future_delayed_drive.py`閿涘湯HA256 `6799b7e9閿?36cc8`閿涘鎷?
- 濮ｅ繋閲滈崘宕囩摜鐠囪缍嬮崜宥呮姎閿涘苯澧犻惉缁樐侀崹瀣嫲 V8 閸氬嫭甯归悶鍡曠濞嗏槄绱遍崜宥囩伄閸斻劋缍旈敓?`target_frame = frame_now + delay_frames` 閸忋儵妲﹂敓?
- 闂冪喎鍨敓?`target_frame <= frame_now` 閻ㄥ嫬濮╂担婊嗩潶閸欐牕鍤敍灞藉絿閺堚偓閺傛壆娈戞稉鈧弶鈩冨⒔鐞涘矉绱遍梼鐔峰灙閺堫亜姘ㄧ紒顏勫灟閿?V8 閸斻劋缍旈敓?
- 姒涙顓?`delay_frames = checkpoint 閿?k = 63`閿涙稑褰查敓?`--delay-frames 0/16/32` 閸嬫艾顕悡褝鎷?
- 娣囨繄鏆€ 0.3 缁夋帟娴嗛崥鎴︽閸掕绱遍弮銉ョ箶闁劕鍠呯粵鏍唶閿?`source`閿涘潷redictor / v8_warmup / v8_fallback閿涘鈧垢redictor/V8 閸斻劋缍旈妴浣烘窗閺嶅洤鎶氶妴渚€妲﹂崚妤呮毐鎼达箑鎷伴柆銉︾ゴ閿?

**濞村鐦崨鎴掓姢閿涘牅绮?`SupervisedLearning` 閻╊喖缍嶉敍澶涚窗**

```powershell
cd E:\exchange-epfl\Machine_Learning\Project2\SupervisedLearning

D:\Anaconda\python.exe .\future_delayed_drive.py `
  --predictor .\future_action\checkpoints\future_action_k63.pt `
  --v8 .\checkpoints\bc_model_v8.pt `
  --state "E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\mgba_start.state" `
  --delay-frames 63 `
  --max-seconds 600 `
  --max-decisions 4000 `
  --max-steer-seconds 0.3 `
  --log-dir .\log\future_delayed_k63
```

鏉╂劘顢戦崥搴㈠瘻閹绘劗銇氶敓?mGBA 閿?**Tools > Scripting** 閸旂姾娴?Lua閿涙稖鍓奸張顑跨窗閼奉亜濮╅崝鐘烘祰鐎涙ɑ銆傞獮璺虹磻婵鈹氭す韬测偓鍌滅波閺夌喎鎮楀Λ鈧弻銉窗

- `log\future_delayed_k63\summary.json` 閿?`finished`閵嗕梗max_lap/max_cp`閵嗕梗source_counts`閵嗕梗action_counts`閿?
- `decisions.jsonl` 娑擃厽娓堕崥搴濈閿?`source=predictor` 閻ㄥ嫪缍呯純顕嗙礉娴犮儱寮烽崡鈥茬秶閸撳秴鎮楅敓?`predictor_mask`/`v8_mask`/`speed`/`lap`閿?

**閸掋倛顕伴敓?* 閿?`finished=true`閿涘矁顕╅弰搴℃鏉╃喎澧犻惉璇插З娴ｆ粏鍤︾亸鎴ｅ厴鐠烘垵鐣稉鈧仦鈧敍娑滃閸椻€茬秶娑撴柨宕辨担蹇撳瀹告彃銇囬敓?`source=predictor`閿涘矂妫舵０妯烘躬鐠囥儱娆㈡潻鐔虹摜閿?閸撳秶鐏Ο鈥崇€烽敍娑滃娑撯偓閻╂潙浠犻敓?`v8_warmup`閿涘矁顕╅弰搴ㄦЕ閿?鐢冨娇闁槒绶張澶庮嚖閵嗗倽瀚?63 鐢冦亼鐠愩儻绱濋崘宥堢獓 `--delay-frames 32` 閿?`--delay-frames 0` 閸栧搫鍨庨垾婊冩鏉╃喖鏆辨惔锔光偓婵呯瑢閳ユ粌澧犻惉缁樐侀崹瀣拱闊偀鈧縿鈧倽绻栭弰顖涘赴缁便垺鈧囨４閻滎垽绱濇稉宥囩搼娴滃骸甯?V8 閹貉冨煑閹存牞顕㈤棅鎶筋暕閸涘﹥鏌熷鍫㈡畱閹存劕濮涢敓?

### 9. 瀵ゆ儼绻滈崜宥囩伄妞归箖鈹掔紒鎾寸亯閿?delayed-V8 鐎靛湱鍙?

**鐎圭偞婧€缂佹挻鐏夐敓?* 閻劍鍩涙潻鎰攽 `--delay-frames 63` 閸氬函绱濇潪锕佺窢缂佸繐鐖堕幘鐐差暰閸椻剝顒撮敍灞炬閺勫彞绗夐敓?V8閵嗗倽顕氬▎銈忔嫹閿熷€燁攽濞屸剝婀佸锝呯埗閺€璺虹啲閿涙瓪log\future_delayed_k63\summary.json` 娑撳秴鐡ㄩ崷顭掔礉`decisions.jsonl` 閿?0 鐎涙濡敍灞肩稻閻ｆ瑤绗呴敓?70 瀵姵鐦?15 濮濄儲鍩呴崶淇扁偓鍌涘瘻閹搭亜娴橀弬鍥︽閸氬秶绮虹拋鈽呯窗`predictor` 鐟欙箑褰?42 瀵姰鈧梗v8_fallback` 鐟欙箑褰?28 瀵姰鈧咖allback 瀵板牆顦块敍宀冾嚛閺勫氦绻栧▎鈥茬瑝閺勵垰鍏遍崙鈧惃鍕ㄢ偓婊呭嚱妫板嫭绁撮崳銊╂４閻滎垪鈧繐鎷?

**閸忔娊鏁崠鍝勫瀻閿涙岸顣╁ù瀣珤瀵ゆ儼绻?閿?V8 瀵ゆ儼绻滈敓?*
- 閻喐顒滈敓?delayed V8 閺勵垽绱伴敓?t 閿?`frame_t` 閿?V8閿涘本濡?`V8(frame_t)` 閻ㄥ嫮绮ㄩ弸婊勫笓闂冪喎鍩?t+k 閸愬秵澧界悰宀嬬幢濡€崇€锋禒宥嗘Ц閸氬奔绔存稉顏勭秼閸撳秴濮╂担婊冨毐閺佸府绱濋崣顏呮Ц閸斻劋缍旈弲姘啊 k 鐢嶆嫹?
- 閻滄澘婀惃鍕暕濞村娅掓稉宥嗘Ц delayed V8閿涙艾鐣犵拋顓犵矊閻╊喗鐖ｉ敓?`frame_t 閿?human_action_{t+k}`閿涘本妲告稉鈧敓?*閺堫亝娼甸崝銊ょ稊閸掑棛琚敓?*閵嗗倹濡哥€瑰啫娆㈤敓?k 鐢勫⒔鐞涘矉绱濈粵澶夌艾閿?t 閺冭泛鍩㈤惃鍕＋閻㈠娼版０鍕ゴ t+k 閻ㄥ嫬濮╂担婊愮礉閼板奔绗栨潪锕佺窢閸︺劏绻?k 鐢囧櫡閿?V8/閼奉亣闊╅崝銊ょ稊妞瑰崬濮╅敍宀€濮搁幀浣稿瀻鐢啫鍑＄紒蹇撲焊缁傝崵銇氶弫娆欐嫹?
- 閸ョ姵顒濋垾婊冪安鐠囥儱鎷?V8 婢堆嗗毀閻╃缍嬮垾婵嗗涧閿?delayed V8 閹存劗鐝涢敍灞筋嚠妫板嫭绁撮崳銊ょ瑝閹存劗鐝涢敍娑滎洣妤犲矁鐦夋潻娆庨嚋閸嬪洩顔曢敍灞界箑妞よ宕熼悪顒冪獓 `--source v8`閿?

**瀹告彃濮為崗銉ヮ嚠閻撗冪磻閸忕绱?* `future_delayed_drive.py --source {predictor,v8}`閵嗕繖--source v8 --delay-frames 63` 閹靛秵妲搁垾婊勫Ω V8 鏉堟挸鍤鎯扮箿閿?1 缁夋巻鈧繄娈戦獮鎻掑櫍鐎圭偤鐛欓敍娑滎嚉濡€崇础**鐎瑰苯鍙忔稉宥呭鏉炲鈧椒绗夋潻鎰攽妫板嫭绁撮敓?*閿涘苯褰ч敓?V8 閸斻劋缍旈幒鎺楁Е閿涘矂浼╅崗宥呭閻粯甯归悶鍡樺珛閹便垹鎯婇悳顖樷偓淇?-source predictor` 閺勵垱婀弶銉ュЗ娴ｆ粍膩閸ㄥ娈戝鎯扮箿鐎圭偤鐛欓妴鍌欒⒈閼板懘妲﹂崚妞尖偓浜€armup閵嗕公allback 閸滃矁娴嗛崥鎴︽閸掕泛鐣崗銊ф祲閸氬矉鎷?

**娑撳绔村銉ュ帥閿?delayed V8閿?*

```powershell
cd E:\exchange-epfl\Machine_Learning\Project2\SupervisedLearning

D:\Anaconda\python.exe .\future_delayed_drive.py `
  --source v8 `
  --v8 .\checkpoints\bc_model_v8.pt `
  --state "E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\mgba_start.state" `
  --delay-frames 63 `
  --max-seconds 600 `
  --max-decisions 4000 `
  --log-dir .\log\future_delayed_v8_k63
```

閸掋倛顕伴敓?
- 閿?delayed V8 鐎瑰本鍨氬В鏃囩/閹恒儴绻?V8閿涘矁顕╅敓?*瀵ゆ儼绻滈張顒冮煩閸欘垱甯撮敓?*閿涘矂妫舵０妯烘躬妫板嫭绁撮崳銊ㄧ箹娑擃亝婀弶銉ュЗ娴ｆ粍膩閸ㄥ绱濇稉宥呯安閻╁瓨甯磋ぐ鎾村付閸掕泛娅掗敓?
- 閿?delayed V8 娑旂喐鎸掓晶娆忓幢濮濅紮绱濈拠瀛樻 1 缁夋帒绱戦悳顖氭鏉╃喐婀伴煬顐＄窗閻潙娼栭幒褍鍩楅敍宀勵暕濞村娅掗崣顏呮Ц鐞涖劎骞囬弴鏉戞▕閿?
- 閸欘亝婀侀敓?delayed V8 闁俺绻冮崥搴礉閹靛秴鈧厧绶辩紒褏鐢荤拋銊啈妫板嫭绁撮崳銊ヮ洤娴ｆ洝藟閸嬪灝娆㈡潻鐕傜礄娓氬顩ч弴瀵哥叚 delay閵嗕線妫撮悳顖濐唲缂佸啨鈧焦鍨ㄩ崣顏勬躬 V8 閸氬苯鎮滈弮鏈靛▏閻㈩煉绱氶敓?

**缂佹捁顔戞潏鍦櫕閿?* 閻╊喖澧犻崣顏囧厴绾喖鐣鹃垾婊堫暕濞村娅掑鎯扮箿 63 鐢冪杽閺堟椽鈹氭す璺恒亼鐠愩儮鈧繐绱辨稉宥堝厴閹诡喗顒濋弬顓♀枅閳ユ粈鎹㈡担鏇炴鏉╃喖鍏樻稉宥堫攽閳ユ縿鈧倸銇戠拹銉︾壉閺堫兛绻氶悾娆欑礉娑撳秴鍟撻幋鎰邦暕濞村娅掗崣顖氱暚鐠ф冻鎷?

### 10. 闂傤厾骞嗛拏鎼侇洿妫板嫭绁撮敓?v1閿?026-12-12閿?

**閻╊喗鐖ｆ稊锔肩窗** [ClosedLoopPrediction.md](ClosedLoopPrediction.md)閵嗗倻鏁?V8 鐎圭偤妾す楣冣敀閺冦儱绻旈弸鍕偓鐘偓婊堟４閻滎垳濮搁敓?閿?V8 閺堫亝娼甸崝銊ょ稊閳ユ繃鏆熼幑顕嗙礉鐠侇厾绮屾稉鈧稉顏勬鏉╃喖顣╁ù瀣珤閿涘矂鐛欑拠浣规Ц閸氾附鐦禍铏硅缁€鐑樻殌鐠侇厾绮岄惃鍕磻閻滎垶顣╁ù瀣珤閺囧菙閿?

**鐎圭偟骞囬敓?*
- `SupervisedLearning/closed_loop_build.py`閿涙碍澹傞敓?`log/drive_*` 閿?BMP 閿?`decisions.jsonl`閿涘本鐦￠敓?BMP 娴ｆ粈璐熸潏鎾冲弳閿涘苯褰?`frame_i + 63` 闂勫嫯绻庨張鈧潻鎴濆枀缁涙牜娈?V8 `predicted_mask` 娴ｆ粈璐熼弽鍥╊劮閿涙稒瀵滈弫瀵告磸閺冦儱绻旈崚鎺戝瀻閵嗗倸绶遍敓?**915 閿?*閿涙俺顔勯敓?784閵嗕線鐛欓敓?59閵嗕焦绁撮敓?72閿涙稒鐖ｉ敓?A 349閵嗕阜ight+A 205閵嗕俯eft+A 361閿?
- `SupervisedLearning/closed_loop_train.py`閿涙艾顦查敓?`BehaviorCloningCNN`閿涘奔绮?V8 閸掓繂顫愰崠鏍电礉20 epochs閿涘本瀵滄宀冪槈 macro-F1 闁膩閵嗗倷瀵岄弶鍐櫢 `closed_loop/checkpoints/closed_loop_k63.pt`閿涘HA256 `cf2b95da閿?4119c2`閿?

**缁傝崵鍤庣紒鎾寸亯閿?*

| 濡€崇€?| 妤犲矁鐦?macro-F1 | 濞村鐦?macro-F1 | 瀹革箑褰敓?| 閸欏啿褰敓?| 閻╃顢戠拠顖涘Г |
|---|---:|---:|---:|---:|---:|
| closed_loop_k63閿涘湸8 閸掓繂顫愰崠鏍电礆 | 0.4766 | 0.4687 | 0.577 | 0.5625 | 0.667 |
| closed_loop_k63_scratch閿涘牅绮犻梿璁圭礆 | 0.4774 | 0.4397 | 0.5 | 0.3125 | 0.5 |
| closed_loop_k63_unbalanced | 0.4088 | 0.3810 | 0.308 | 0.25 | 0.4 |

缁傝崵鍤庨幐鍥ㄧ垼娑撳秹鐝敍灞肩瑬娑撶粯膩閸ㄥ娲跨悰宀冾嚖閹躲儱浜告姗堢幢鐎瑰啫褰ф担婊€璐熺粵娑⑩偓澶涚礉閺堚偓缂佸牏婀呴梻顓犲箚妞归箖鈹掗敓?

**鐎圭偞婧€濞村鐦敍鍫滃瘜濡€崇€烽敍澶涚窗**

```powershell
cd E:\exchange-epfl\Machine_Learning\Project2\SupervisedLearning

D:\Anaconda\python.exe .\future_delayed_drive.py `
  --source predictor `
  --predictor .\closed_loop\checkpoints\closed_loop_k63.pt `
  --v8 .\checkpoints\bc_model_v8.pt `
  --state "E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\mgba_start.state" `
  --delay-frames 63 `
  --max-seconds 600 `
  --max-decisions 4000 `
  --log-dir .\log\closed_loop_k63
```

閼汇儳娲块柆鎾诡嚖鏉烆剚妲戦弰鎾呯礉閸愬秵濡?`--predictor` 閹广垺鍨?`.\closed_loop\checkpoints\closed_loop_k63_scratch.pt`閿涘本妫╄箛妤冩窗瑜版洘宕查敓?`.\log\closed_loop_scratch`閵嗗倸寮芥＃鍫熸閿?`summary.json`閵嗕梗decisions.jsonl` 閸滃苯宕辨担蹇庣秴缂冾喚娈戦幋顏勬禈閿?

**閸掋倛顕伴敓?* 閼汇儵妫撮悳顖濇崁妫ｅ繑膩閸ㄥ鐣幋鎰槷閿?閹恒儴绻?V8閿涘奔绻氶悾娆欑幢閼汇儰绮涢幘鐐差暰閿?delayed V8 濮濓絽鐖堕敍宀冾嚛閺勫簼绮庨幑銏ｎ唲缂佸啫鍨庣敮鍐х瑝婢剁噦绱濇稉瀣╃濮濄儵娓剁憰浣烘埂閿?DAgger閿涙稖瀚?delayed V8 娑旂喎銇戠拹銉礉闂傤噣顣介崷銊ユ鏉╃喐婀伴煬顐犫偓鍌欓獓閻椻晪绱癭closed_loop/data/closed_loop_pairs_k63.npz`閵嗕梗closed_loop/log/*.json`閵嗕梗closed_loop/checkpoints/*.pt`閿?

### 11. PD 闂傤厾骞嗘０鍕ゴ閹貉冨煑閿?026-12-12閿?

**閻劍鍩涘鍕閿?* 閳ユ粓妫撮悳顖椻偓婵囧瘹妫板嫭绁撮崳銊х舶閸戠儤婀弶銉ュ棘閼板喛绱漃D 閹貉冨煑閸ｃ劎鏁よぐ鎾冲閸欏秹顩崢鏄忔嫹鏉╂瑤閲滈崣鍌濃偓鍐跨礉閼板奔绗夐弰顖涘Ω妫板嫭绁撮崝銊ょ稊閹烘帡妲﹂敓?

**娣団€冲娇鐎规矮绠熼敍鍫濆З娴ｆ粌鍨庨弫棰佺瑐閿?PD閿涘绱?*
- `s_future = P_future(left) - P_future(right)`閿涘本娼甸懛顏勫閻粯膩閸ㄥ绱?
- `s_v8 = P_v8(left) - P_v8(right)`閿涘本娼甸敓?V8 瑜版挸澧犻崣宥夘洯閿?
- `error = s_future - s_v8`閿?
- `command = s_v8 + Kp*error + Kd*(error - previous_error)`閿?
- `command > threshold` 閿?Left+A閿涘畭< -threshold` 閿?Right+A閿涘苯鎯侀敓?A閿?
- 姒涙顓?`Kp=1.0, Kd=0.25, threshold=0.15`閿涘苯濮╂担婊冨瀻閺佹澘鍘?EMA 楠炶櫕绮﹂敓?

**鏉堝湱鏅敓?* 瑜版挸澧犻柆銉︾ゴ濞屸剝婀佸Ο顏勬倻娴ｅ秶鐤?閼割亜鎮滅憴鎺炵礉閹碘偓娴犮儴绻栨稉宥嗘Ц閻椻晝鎮婂Ο顏勬倻 PD閿涙稖绻栭弰顖氬З娴ｆ粍顩ч悳鍥︾瑐閻ㄥ嫬澧犻敓?PD 閸欏秹顩妴鍌滄埂濮濓絿娈戝Ο顏勬倻 PD 闂団偓鐟曚礁鍘涢崑姘虫簠閿?閸欏倽鈧啰鍤庡Λ鈧ù瀣ㄢ偓鍌濈箹娑擃亞澧楅張顑跨瑝闂団偓鐟曚線鍣搁弬鎷岊唲缂佸喛绱濋崣顖滄纯閹恒儳鏁?`future_action_k63.pt` 閿?`closed_loop_k63.pt`閿?

**鐎圭偟骞囬敓?* `SupervisedLearning/future_pd_drive.py`閿涘湯HA256 `8ed8d564閳ヮ泬05c84`閿涘鎷?

**濞村鐦崨鎴掓姢閿?*

```powershell
cd E:\exchange-epfl\Machine_Learning\Project2\SupervisedLearning

D:\Anaconda\python.exe .\future_pd_drive.py `
  --predictor .\future_action\checkpoints\future_action_k63.pt `
  --v8 .\checkpoints\bc_model_v8.pt `
  --state "E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\mgba_start.state" `
  --kp 1.0 --kd 0.25 --threshold 0.15 --ema 0.5 `
  --max-seconds 600 --max-decisions 4000 `
  --log-dir .\log\future_pd_k63
```

閹广垽妫撮悳顖濇崁妫ｅ繑娼堥柌宥嗘閸欘亝鏁奸敓?

```text
--predictor .\closed_loop\checkpoints\closed_loop_k63.pt
--log-dir .\log\closed_loop_pd_k63
```

**鐠嬪啫寮崗銉ュ經閿?* 閻╂挳浜剧拠顖濇祮 閿?閹绘劙鐝?`threshold` 閹存牠妾烽敓?`kp`閿涙稑寮芥惔鏂裤亰閿?閿?閹绘劙鐝?`kp`閿涙稑涔忛崣铏閿?閿?閹绘劙鐝?`ema` 閹存牠妾烽敓?`kd`閵嗗倸寮芥＃鍫熸閿?`summary.json`閵嗕梗decisions.jsonl` 閸滃苯宕辨担蹇斿焻閸ユ拝鎷?

### 12. 鐠侯垳鍤?1 閻╊喗鐖ｆ稊锔肩窗V8 + PD + 娴滅尨绱欓敓?1 Hz 鐠囶參鐓跺楦款唴閿?

**閻樿埖鈧焦娲块弬甯礄2026-12-13閿?*閵嗏偓娑撳鐖?Agent 閸忓牐顕?**12.9**閿涘本瀵滈崗鏈佃厬閻ㄥ嫭顐兼惔蹇斿⒔鐞涘矉鎷?2.8 娣囨繄鏆€娑撹櫣婀℃禍鍝勵嚠閻撗冪杽妤犲矁顫夐懠鍐挎嫹?2.1閿?2.7 閺勵垱妫張鐔活啎閹绱濋崗鏈佃厬閻ㄥ嫬濮╂担婊冩▕閿?PD閵嗕礁娴愮€规碍鏆ｇ粔鎺撴尡閹躲儱鎷扮紓鐑樺瘻闁款喗妞傞悽銊ョ紦鐠侇喕鍞弴鍨冀妫ｅ牆娼庢稉宥堢箻閸忋儵绮拋銈呯杽閻滃府鎷?

#### 12.1 娑撯偓閸欍儴鐦?

V8 缂佈呯敾娴ｆ粈璐熼垾婊勫厒閹簼绠炲鈧垾婵堟畱閸欏倽鈧喛绱盤D 閹貉冨煑閸ｃ劍濡?V8 閻ㄥ嫭婀￠張娑樺З娴ｆ粌鎷伴悳鈺侇啀瑜版挸澧犵€圭偤妾幐澶愭暛閸嬫碍鐦潏鍐跨礉閻㈢喐鍨氭稉鈧稉顏喦旂€规氨娈戝楦款唴閿涙稒鐦￠敓?60 鐢嶇礄閿?1 缁夋帪绱氶崥鎴犲负鐎硅埖鎸遍敓?**Left / Right / Straight**閿涘瞼甯虹€硅埖澧界悰灞芥倵閿涘奔绗呮稉鈧敮褔鍣搁弬鎷岊吀缁犳绱濊ぐ銏″灇娴滃搫婀悳顖炲櫡閻ㄥ嫰妫撮悳顖ゆ嫹?

#### 12.2 閺佺増宓侀敓?

```text
frame_t
  -> V8 -> p_v8(left/right) -> r_t = P(left) - P(right)
player_mask_t閿涘潰GBA 瑜版挸澧犻幐澶愭暛閿?
  -> y_t = +1 (left) / -1 (right) / 0 (straight)
error_t = r_t - y_t
command_t = y_t + Kp * error_t + Kd * (error_t - error_{t-1})
command_t > threshold  -> 閹绢厽濮?"Left"
command_t < -threshold -> 閹绢厽濮?"Right"
閸氾箑鍨?                   -> 閹绢厽濮?"Straight"
閻溾晛顔嶉敓?-> 閹稿鏁?-> 閿?1 缁夋帒鎮楅柌宥咁槻
```

- V8 娴犲秳浜掗敓?15 Hz 閹恒劎鎮婇敍灞肩稻**閹绢厽濮ゅВ蹇曞 60 鐢傜閿?*閿涙稐琚卞▎鈩冩尡閹躲儰绠ｉ梻鏉戝涧閺囧瓨鏌婇崘鍛村劥閸掑棙鏆熼敍灞肩瑝鏉╃偟鐢荤拠纾嬬樈閿?
- 閹稿洣鎶ょ拠宥呭涧娣囨繄鏆€娑撳閲滈惌顓＄槤閿涘矂浼╅崗宥堫嚔闂婅櫕鍩呴弬顓ㄧ窗`Left`閵嗕梗Right`閵嗕梗Straight`閿?
- `player_mask` 娴犲骸褰ч敓?mGBA 濡椼儲甯寸拠璇插絿閿涙稒鐥呴張澶屽负鐎硅埖瀵滈柨顔芥 `y_t=0`閵嗗倽瀚㈠銉﹀复鐠囪绗夐崚鐗堝瘻闁款噯绱濋崚娆戞暏娑撳﹣绔撮弶鈥崇紦鐠侇喕缍旈敓?feedback閿涘苯鑻熼崷銊︽）韫囨鐖?`feedback_fallback=true`閿?
- PD 閸欏倹鏆熸妯款吇閸忓牆褰?`Kp=1.0, Kd=0.25, threshold=0.2`閿涙稑濮╂担婊冨瀻閺佹澘浠?EMA 楠炶櫕绮﹂妴鍌溞濋崚鍡涖€嶉弳鍌涙娑撳秴濮為敍宀勪缉閸忓秶娲块柆鎾剁柈缁夘垵顕ゆ潪顒婃嫹?

#### 12.3 娑撹桨绮堟稊鍫モ偓澶庣熅閿?1

- V8 瀹歌尙绮＄悮顐︾崣鐠囦浇鍏樼€瑰本鍨氬В鏃囩閿涙稖鐭鹃敓?2 閻ㄥ嫰顣╁ù瀣珤缁傝崵鍤庨崣顏呮箒閿?0.47 macro-F1閿涘苯鐤勯張鍝勬鏉╃喖鈹氭す璺恒亼鐠愩儻鎷?
- 1 缁夋帊绔村▎鈩冩纯閺傛壆顑侀崥鍫滄眽閻ㄥ嫬寮芥惔鏂挎嫲閻叀顕㈤棅铏闂€鍖＄礉娑撳秳绱伴崙铏瑰箛 15 Hz 閹绢厽濮ょ悮顐ョ箾缂侇厽鍩呴弬顓犳畱闂傤噣顣介敓?
- PD 閼宠姤濮傞敓?V8 鏉堟挸鍤惃鍕閸旑煉绱濋獮璺哄焺閻劎甯虹€硅泛缍嬮崜宥嗗瘻闁款喖浠涢崣宥夘洯閿涙盯顣╁ù瀣珤濞屸剝婀侀崣宥夘洯閿涘矂鏁婃禍鍡樻￥濞夋洜绫傚锝忔嫹?
- 娴滆櫣娈戦幍褑顢戝鎯扮箿閺勵垵鐭鹃敓?1 閻ㄥ嫪瀵岀憰浣风瑝绾喖鐣鹃幀褝绱盤D 閿?D 妞ょ懓褰叉禒銉╁劥閸掑棜藟閸嬪尅绱濇担鍡涙付鐟曚礁婀€圭偞婧€娑擃參鍣哄ù瀣舵嫹?
- 鐠侯垳鍤?2 娣囨繄鏆€娑撳搫顕敓?閸欘垶鈧褰侀崜宥夘暕鐠€锔肩礉娑撳秳缍旀稉杞板瘜閺傝顢嶉敓?

#### 12.4 娑撳孩妫€圭偤鐛欓惃鍕隘閿?

- 閿?`priority` 鐠囶參鐓堕敍姘槨 ~1.7 缁夋帊绔撮弶鈽呯礉娴ｅ棗鍞寸€硅娼甸敓?V8 瑜版挸澧犻崝銊ょ稊閿涘本鐥呴敓?PD閿涘奔绡冨▽鈩冩箒閻溾晛顔嶉幐澶愭暛 feedback閿涙稑鐤勯張鍝勭暚閺佹潙鎳℃稉顓濈矝娴ｅ函鎷?
- 閿?`future_action` / `closed_loop` 瀵ゆ儼绻滄す楣冣敀閿涙碍濡告０鍕ゴ閸斻劋缍旈幒鎺楁Е閸氬孩澧界悰宀嬬礉瀵偓閻滎垰娆㈡潻鐕傜礉閸掑棗绔峰鍌溞╅敍灞藉嚒婢惰精瑙﹂敓?
- 鐠侯垳鍤?1閿涙矮绗夐幒鎺楁Е閺堫亝娼甸崝銊ょ稊閿涙稒鐦″▎鈩冩尡閹躲儲妲搁弽瑙勫祦瑜版挸澧?V8 + 瑜版挸澧犻悳鈺侇啀閹稿鏁粻妤€鍤敓?*瑜版挸澧?娑撳绔寸粣妤€褰涘楦款唴**閿涘本鎸遍幎銉ユ倵缁斿鍩㈡潻娑樺弳娑撳绔撮敓?feedback閿?

#### 12.5 鐎圭偟骞囩拋鈥冲灊

1. 閺傛澘顤?`SupervisedLearning/v8_pd_advisor.py`閿涘苯顦查敓?`common.open_bridge`閵嗕礁褰ч敓?Lua閵嗕梗bc_model_v8.pt`閿?
2. 閿?15 Hz 鐠囪鎶氶敓?`player_mask`閿涘8 閿?`r_t`閿涙稑鍞撮柈銊﹀瘻 `--advice-frames 60` 閼辨艾鎮庨敍鍫滅伐婵″倸褰囬張鈧敓?8 娑擃亜鍠呯粵鏍畱娑擃厺缍呴敓?EMA閿涘鎮楅敓?PD閿?
3. 閿?`audio_output.AudioOutput` + 閻叀鐦?`Left/Right/Straight`閿涙稐绻氱拠浣疯⒈濞嗏剝鎸遍幎銉ょ瑝闁插秴褰旈敓?
4. 閺冦儱绻旈柅鎰枀缁涙牞顔囬敓?`frame, r_t, y_t, error, derivative, command, advice, spoken, player_mask`閿涙稒鐦?1 缁夋帞鐛ラ崣锝堫唶瑜版洘妲搁崥锔藉⒔鐞涘奔绨″楦款唴閵嗕椒绗呮稉鈧粣妤€褰涢敓?V8 閺傜懓鎮滈敓?
5. 娑撯偓閿?60 缁夋帊姹夊銉┾敋妞硅埖绁寸拠鏇礉閸氬本顒炶ぐ鏇㈢叾閿涙稐绗岄敓?`priority_60s`閵嗕工head 閺傝顢嶇€佃鐦敓?

#### 12.6 妤犲本鏁归幐鍥ㄧ垼

- 瀹革箑褰搁弰鐘茬殸濮濓綇鎷烽敍宀冾嚔闂婂厖绗夐幋顏呮焽閿涙稑缂撶拋顕€顣堕悳鍥╁ 1 閿?缁夋帪绱濇稉宥堢Т閿?1.2 閿?缁夋帪鎷?
- 閻溾晛顔嶉崷銊ユ儔閸掓澘缂撶拋顔兼倵閻ㄥ嫪绗呮稉鈧粣妤€褰涢崘鍛杽闂勫懏瀵滈柨顔荤瑢瀵ら缚顔呴崥灞芥倻閻ㄥ嫭鐦笟瀣剁礄follow rate閿涘鎷?
- 閻喎鐤勯崗銉ラ泦閸撳秵妲搁崥锔剧舶閸戠儤顒滅涵顔芥煙閸氭埊绱遍惄鎾壕鐠囶垱濮ゅ▎鈩冩殶/閸掑棝鎸撻敓?
- 60 缁夋帒鍞撮弰顖氭儊閸椻€愁暰閵嗕線鈧棜顢戦妴浣告箑閿?濡偓閺屻儳鍋ｉ弰顖氭儊濮濓絽鐖堕幒銊ㄧ箻閿?
- 娑撴槒顫囬敍姘Ц閸氾附鐦敓?priority / ahead 閺囧瓨绔诲Δ姘モ偓浣规纯閸欘垱澧界悰宀嬫嫹?

#### 12.7 鏉堝湱鏅?

- 鏉╂瑦妲?*閸斻劋缍旈崚鍡樻殶娑撳﹦娈?PD**閿涘奔绗夐弰顖ゆ嫹閿熻棄鎮滄担宥忔嫹?閼割亜鎮滅憴鎺旀畱閻椻晝鎮?PD閿涙稑缍嬮崜宥変淮濞村鐥呴張澶涙嫹閿熻棄鎮滅拠顖氭▕閿?
- V8 閸愯崵绮ㄩ敍灞肩瑝闁插秵鏌婄拋顓犵矊閿涙备D 閸欘亣鐨?`Kp/Kd/threshold/EMA`閿?
- 娴滆櫣娈戦崣宥呯安瀵ゆ儼绻滈崪灞炬Ц閸氾箑鎯夋禒搴＄紦鐠侇喖褰ч懗钘夌杽閺堢儤绁撮柌蹇ョ礉娑撳秷鍏橀悽杈╊瀲缁炬寧妫╄箛妞惧敩閺囧尅鎷?
- 閿?PD 閸︺劎娲块柆鎾冲冀婢跺秷顕ゆ潪顒婄礉閸忓牊褰侀敓?`threshold`閿涙稖瀚㈤崗銉ラ泦閸欏秴绨查幈顫礉閸忓牊褰侀敓?`Kp` 閹存牜缂夐敓?`advice-frames`閿?

#### 12.8 閺傝顢嶆径宥嗙壋娑撳簼绗呭〒闀愭唉閹恒儻绱?026-12-13閿涘苯绶熺€圭偞绁撮敓?

**閹笛嗩攽瀵ら缚顔呮导妯哄帥閿?12.2閿?2.7 閻ㄥ嫰绮拋銈呭棘閺佸府鎷?* 缁楊兛绔撮悧鍫濅粵閸愯崵绮?V8 閻ㄥ嫯顕㈤棅鍐插妞规拝绱濋悳鈺侇啀婵绮撻幒灞惧綑閹稿鏁妴鍌涚槨濞嗐倧鎷烽敓钘夌檪閺堚偓閺傛壆鏁鹃棃顫礉閸掋倖鏌囬悳鈺侇啀閺勵垰鎯佹潻姗€娓剁憰浣瑰絹缁€鎭掆偓鍌氬斧 PD 娣囨繄鏆€娑撹櫣顬囩痪鍨嚠閻撗佲偓鍌濐洣妤犲矁鐦夐惃鍕６妫版ɑ妲搁敍灞藉閸忋儳甯虹€硅埖瀵滈柨顔煎冀妫ｅ牆鎮楅敍宀冨厴閸氾箑鍣虹亸鎴﹀櫢婢跺秴鎷伴柨娆掝嚖閹绘劗銇氶敍灞芥倱閺冩湹绻氶幐浣瑰灗閹绘劙鐝€圭偤妾す楣冣敀鐞涖劎骞囬敓?

**娑撹桨绮堟稊鍫濆帥閺€褰掔帛鐠併倖鏌熼敓?*

- 娴狅絽鍙?`Kp=1`閿涘苯绶遍敓?`u_t = r_t + 0.25 鑴?(铻杛_t 閿?铻杫_t)`閵嗗倹瀵滈柨顔荤箽閹镐椒绗夐崣妯绘閿涘本瀵滈柨顔尖偓鐓庮嚠鏉堟挸鍤▽鈩冩箒瑜板崬鎼烽妴鍌濆楠炶櫕绮﹂崥搴ｆ畱 `r=0.35` 娣囨繃瀵旀稉宥呭綁閿涘瞼甯虹€规湹绮犻惄纾嬵攽閹稿绗呭锕傛暛閿涘畭u` 娴兼矮绮?0.35 闂勫秷鍤?0.10閵嗗倹瀵滈崢鐔兼閸婄》绱濆銈嗘閼汇儲浼嗛柅銏℃尡閹躲儱姘ㄦ导姘瀳 Straight閿涘奔绗呮稉鈧銉ュ嫉閸ョ偛鍩?Left閵嗗倹濡哥€瑰啫鍟撻幋鎰礀瑜版帞鏁ゆ笟瀣ㄢ偓渚?妞ら€涚瑝閼虫垝绻氱拠浣剿夐崑澶告眽閻ㄥ嫬寮芥惔鏂挎鏉╃噦鎷?
- 閿?`priority_60s` 閿?`actual_run` 閿?102 濞嗭紕甯虹€规儼娴嗛崥鎴滅皑娴犳湹鑵戞导鎷岊吀閿?3 濞嗏€虫倱閸氭垼顕㈤棅铏絹閸撳秵鎸辩€瑰被鈧倽绻栭柌宀€鏁ら崶鍝勭暰 1.7 缁夋帊鍙婄粻妤佹闂€鍖＄礉娴滃娆㈡稊鐔烘暠閻溾晛顔嶉幐澶愭暛鐎规矮绠熼妴鍌氱暊閹绘劗銇氶棁鈧憰浣圭ゴ闁插繑妞傞張鐚寸礉娑撳秷鍏樿ぐ鎾村灇閻喎鐤勫顖炰壕鐠囧棗鍩嗛悳鍥ㄥ灗閺傜増鏌熷鍫㈡畱鐎靛湱鍙庨幋鎰摋閿?

**閹稿浜掓稉瀣€庢惔蹇斿⒔閿?*

1. **閸欘亣顕伴幒銉ュ弳閿?* 閸欏偊鎷?`external/audio-output-test/in_game_audio_demo.py` 閻ㄥ嫬褰ч敓?Lua 閿?V8 妫板嫬顦╅悶鍡愨偓鍌滎洣濮濄垹鍟撻柨顔衡偓浣瑰复缁犲府鎷烽敓鍊熷殰閸斻劍顒炴潻娑栤偓鍌氼嚠 logits 閿?softmax閿涘本瀵?checkpoint 閿?`class_masks` 閺勭姴鐨?33 瀹革讣鎷?7 閸欑鎷? 閻╃顢戦妴鍌滃负鐎硅埖鏌熼崥鎴炲瘻娴ｅ秷袙閻緤绱濋崠鍝勫瀻閺夐箖鏁妴浣风矌 A閵嗕焦鏌熼崥鎴︽暛閸滃苯寮芥＃鍫㈠繁婢朵究鈧倻宸辨径渚库偓浣镐箯閸欏啿鎮撻弮鑸靛瘻閵嗕礁鎶氭潻鍥ㄦ埂閹存牗娈忛崑婊勬闂堟瑩绮獮鎯邦唶瑜版洖甯崶鐘偓鍌滎洣濮濄垻鏁ゆ稉濠冾偧瀵ら缚顔呮禒锝嗘禌閻溾晛顔嶆潏鎾冲弳閿?
2. **鐎圭偞妞傞崚銈嗘焽閿涘本瀵滈棁鈧崣鎴濓紣閿?* 閻╊喗鐖ｉ敓?15 Hz閿涘矁顔囪ぐ鏇炵杽濞村顣堕悳鍥モ偓鍌氬帥閻劏绻涚紒顓濊⒈娑擃亙绗夐崥宀€娈戦弬鏉挎姎閺傜懓鎮滄稉鈧懛娣偓浣规付妤傛ɑ顩ч悳鍥ф嫲妫板棗鍘涚粭顑跨癌閸氬秶娈戝顔尖偓鐓庢綆鏉╁洭妲囬崐鍏兼降绾喛顓婚幇蹇撴禈閵嗗倿妲囬崐鐓庢躬瀵偓閸欐垶妫╄箛妞剧瑐闁鐣鹃獮璺哄枙缂佹挶鈧倻甯虹€硅泛鍑￠崥灞芥倻鐏忛亶娼ゆ妯糕偓鍌氫箯閸欒櫕顩ч悳鍥ㄥ复鏉╂垳绗栭惄纾嬵攽鐠囦焦宓佹稉宥堝喕閺冩湹绡冮棃娆撶帛閵嗗倷绮庤ぐ鎾冲帥閸撳秴婀潪顒€鎮滈妴浣哄负鐎规湹绮涢幐澶嬫煙閸氭垿鏁敓?V8 缁嬪啿鐣鹃弨顖涘瘮閻╃顢戦弮鎯邦嚛 Straight閵嗗倻甯虹€硅埖婢楅柨顔兼倵娑撳秷藟閹绢厹鈧倿顩婚悧鍫濆涧閹绘劗銇氭潪顒€鎮滈敍灞捐ˉ闂傘劎鏁遍悳鈺侇啀缁狅紕鎮婇敓?
3. **鐠囶參鐓堕幐澶夌皑娴犳儼袝閸欐埊鎷?* 妫板嫮绱﹂敓?Left閵嗕阜ight閵嗕讣traight閵嗗倹鏌熼崥鎴濆綁閸栨牜菙鐎规艾鎮楃亸钘夋彥閹绢厽濮ら敍灞肩瑝閿?60 鐢勬殻閻愬箍鈧倻瀹?1 閿?缁夋帊缍旀稉鍝勯挬閸у洭顣堕悳鍥︾瑐闂勬劧绱濋惄鎾壕閸忎浇顔忛梹鎸庢闂傛潙鐣ㄩ棃娆嶁偓鍌氭倱娑撯偓娴滃娆㈤崣顏呭絹缁€杞扮濞嗏槄绱濋幘顓炲婢跺秵鐓￠張鈧弬鏉挎姎閸滃本瀵滈柨顔衡偓鍌涙尡閺€鐐埂闂傜繝绗夐崣鐘荤叾閵嗕椒绗夐幒鎺楁Е閿涘瞼鈹栭梻鎻掓倵闁插秵鏌婇崚銈嗘焽閵嗗倽顔囪ぐ鏇㈠櫚鐢佲偓浣瑰腹閻炲棎鈧礁鈧瑩鈧鈧焦濮傞崚璺哄斧閸ョ姰鈧浇顕Ч鍌氬挤鐎圭偤妾崙鍝勶紣閸滃瞼绮ㄩ弶鐔告闂傛番鈧倻鏁ら崥灞绢劄瑜版洟鐓堕弽鎼佺崣閿涘本妫ゅ▔鏇熺ゴ閸掓壆娈戠€涙顔岄悾娆戔敄閿?
4. **閸忓牏顬囩痪鍧楃崣闁槒绶敓?* 閸氬奔绔寸紒鍕暰闂堫澀绗岄幐澶愭暛閸ョ偞鏂佸В鏃囩窛閿?PD閵嗕椒绮?V8 娴滃娆㈤幓鎰仛閵嗕箓8 閸旂姵瀵滈柨顔煎冀妫ｅ牄鈧倽鍤︾亸鎴ｎ洬閻╂牕鍨伴幐澶婎嚠閺傜懓鎮滈妴浣风閻╁瓨瀵滅€靛箍鈧胶婀＄€圭偛娲栧锝冣偓浣镐箯閸欏厖缍嗙純顔讳繆鎼达负鈧椒娑崠鍛嫲閹绢厽濮ら張鐔兼？閹广垹鎮滈妴鍌炵崣閺€鎯邦洣濮瑰倷璐熼梿璺哄晸闁款喓鈧線娴傞崥灞芥倻闁插秴顦查幓鎰板晪閵嗕線娴傞崶鐘插灠閸掓氨鍙庨崑姘斥偓宀冃曢崣鎴犳畱閸欏秴鎮滈幋鏍ф礀濮濓絾褰佺粈鎭掆偓渚€娴傛潻鍥ㄦ埂鐞涖儲鎸遍妴鍌氭礀閺€鎯у涧閼充粙鐛欑拠浣瑰絹缁€娲偓鏄忕帆閿?
5. **閸愬秴浠涢惇鐔舵眽鐎靛湱鍙庨敓?* 閸忓牐绐?60 缁夋帗顥呴弻銉︽Ё鐏忓嫨鈧焦瀵滈柨顔款嚢閸欐牕鎷拌ぐ鏇㈢叾閸氬本顒為妴鍌炩偓姘崇箖閸氬函绱濋崥灞肩閻溾晛顔嶉妴浣哥摠濡楋絻鈧焦鐖堕幋蹇涒偓鐔峰閵嗕胶鏁鹃棃銏犲讲鐟欎焦娼禒璺烘嫲鐠佹儳顦敍灞藉瀻閸掝偉绐?A 閺冪姾顕㈤棅鐐解偓涓?閿?V8 娴滃娆㈢拠顓㈢叾閵嗕竼 閸氬本鐗辩拠顓㈢叾閸旂姵瀵滈柨顔煎冀妫ｅ牄鈧倸缂撶拋顔藉瘻 ABC閵嗕竻CA閵嗕竼AB 閸氬嫯绐囨稉鈧潪顕嗙礉濮ｅ繐鐪崶鍝勭暰 60 缁夋帗鐖堕幋蹇旀闂傝揪绱濇穱婵堟殌閸椻剝顒撮崪灞姐亼鐠愩儱鐪妴渚妴涓?娴犲懏鏁奸崣妯绘Ц閸氾缚绶烽幑顔藉瘻闁款喗濮傞崚鑸靛絹缁€鎭掆偓鍌滄暏閻欘剛鐝涢弽鍥ㄦ暈閻ㄥ嫬鍙嗗顖氭勾閺嶅洤鍨界€规碍鏌熼崥鎴濇嫲閹绘劕澧犻柌蹇ョ礉闁灝鍘ら幏鍨綀閹绘劗銇氳ぐ鍗炴惙閻ㄥ嫮甯虹€硅埖瀵滈柨顔荤稊娑撴椽浜剧捄顖滄埂閸婄》鎷?
6. **妤犲本鏁规稉搴″枀缁涙牭鎷?* 闁劕鐪幎銉ユ啞濡偓閺屻儳鍋ｉ崙鈧潻娑樺閵嗕礁宕辨晶娆忔嫲闁棜顢戦弮鍫曟毐閵嗕浇宕忛崷鐗堟闂傛潙宕板В鏃撶礄閸欘垱绁撮弮璁圭礆閵嗕浇顕ら敓?閸掑棝鎸撻妴浣诡劀绾喗鏌熼崥鎴ｇ槤閸︺劌鍙嗗顖氬閹绢厼鐣惃鍕槷娓氬寮烽幓鎰闁插繈鈧倸褰熼幎銉ョ杽闂勫懎鍤竟鏉挎倵 1 缁夋帒鍞撮弬鏉款杻閸氬苯鎮滈幐澶愭暛閻ㄥ嫭鐦笟瀣剁礉閹烘帡娅庡鍙夊瘻鐎靛湱娈戞禍瀣╂楠炶泛鍨崙鍝勫瀻濮ｅ秲鈧倹鐦潏鍐ㄦ倗缂佸嫪鑵戞担宥嗘殶閵嗕浇瀵栭崶鏉戞嫲闁劘鐤嗗顔肩磽閵嗕景 閿?B 鐏忔垼顕ら幎銉ょ瑬妞归箖鈹掔悰銊у箛娑撳秹鈧偓濮濄儻绱濋崘宥囨箙 C 閻╃顕?A 閺勵垰鎯侀張澶愨敋妞硅埖鏁归惄濞库偓鍌氱毌闁插繗鐦捄鎴濆涧娴ｆ粌鍨电粵娑栤偓鍌濆娴犲秵娅橀柆宥呮瀳閺呮熬绱濋崗鍫濆瀻鐟欙綁鍣伴梿鍡愨偓浣稿灲閺傤厹鈧礁鍤竟棰佺瑢閸欏秴绨插鎯扮箿閿涘苯绻€鐟曚焦妞傞崘宥呭礋濞村澧犻惉濠氼暕鐠€锔兼嫹?

**妫ｆ牗澹掓禍銈勭帛** 娑撳搫褰х拠璇插弳閸欙絻鈧胶顬囩痪鍨礀瑜版帞绮ㄩ弸婧库偓浣风閿?60 缁夋帞婀℃禍鐑樻惙娴ｆ粏顕╅弰搴℃嫲閸欘垰顦查崚璺烘嚒娴犮們鈧倻婀℃禍鐑樼ゴ鐠囨洖鎮楃悰銉ゆ唉闁劕鐪?`decisions.jsonl`閵嗕梗summary.json`閵嗕礁鎮撳銉ョ秿闂婂啿鎷?A/B/C 鐎佃鐦悰銊ｂ偓鍌涙弓鐎圭偞绁存い瑙勬绾喗鐖ｆ稉鍝勭窡濞村鈧倹顒濇潪顔荤瑝闁插秷顔?V8閿涘奔绗夌亸鍡氼嚔闂婂啿缂撶拋顔藉复閸忋儴鍤滈崝銊﹀瘻闁款噯鎷?

#### 12.9 瑜版挸澧犻幍褑顢戞禒璇插娑旓讣缍旈崘鑽ょ波 V8閵嗕阜GB 闁捁鐭?PD 娑撳海婀℃禍楦款嚔闂婂疇绶熼崝鈺嬬礄2026-12-13閿?

**瀹歌鎷风拋銈囨畱閻╊喗鐖?*閵嗏偓閻溾晛顔嶉崗銊р柤妞归箖鈹掗妴淇? 鐠囪崵鏁鹃棃銏犲灲閺傤厼濮╂担婊愮礉闂冪喎寮搁惃鍕壕閿?PD 閻欘剛鐝涙导鎷岊吀鏉烇箒绶犻惄绋款嚠闁捁鐭鹃惃鍕秴缂冾喕绗屾潪顒€鎮滈棁鈧Ч鍌︾礉閻溾晛顔嶉幐澶愭暛閸欏秹顩悽銊ょ艾閸掋倖鏌囬弰顖氭儊鏉╂﹢娓剁憰浣瑰絹闁辨帇鈧倽顫嬬憴澶嬪瘮缂侇叀绻嶇悰宀嬬礉鐠囶參鐓堕張鈧径姘槨缁夋帒鎯庨崝銊ょ濞嗗府鎷烽敓钘夊帥鐠烘垿鈧氨顬囩痪鍨嫲閸欘亣顕板ù瀣槸閿涘苯鍟€閿?12.8 閸嬫矮绗佺紒鍕埂娴滃搫顕悡褋鈧倽鐎洪崥鍫ｎ潐閸掓瑤璐熷鍛寸崣鐠囦焦鏌熷鍫礉鐏忔碍妫ら惇鐔舵眽閺€鍓佹抄缂佹捁顔戦敓?

##### 12.9.1 瀹稿弶鐓＄拠浣烘畱閸掑棙鏁稉搴ょ槸閿?

- 瀹稿弶鐗抽敓?[prediction 閸掑棙鏁崶鍝勭暰閻楀牊婀癩(https://github.com/epfl-thl2/MLproject2026-FSD-Full-Self-Drifting/tree/bab1c9d0ccebfbb0be517f9f21fd8f48a7c57d5b/Project2/prediction)閵嗗倹婀伴崷鏉垮讲閿?`git -C external/audio-output-test show origin/prediction:Project2/prediction/src/road_follow.py` 閺屻儳婀呴妴鍌涘复閸忋儲妞傞崶鍝勭暰閹绘劒姘?`bab1c9d0ccebfbb0be517f9f21fd8f48a7c57d5b` 楠炴湹濞囬悽銊у缁斿娲拌ぐ鏇礉娣囨繄鏆€閻滅増婀佺拠顓㈢叾瀹搞儰缍旈崠鍝勬嫲閺堫亝褰佹禍銈嗘暭閸旑煉鎷?
- 妫ｆ牭鎷?GP 閿?`src/road_edges.py` 閿?`src/road_follow.py`閵嗗倹瀵?`examples/road_race_controller.json` 鐟曞棛娲?`RoadFollowConfig`閿涘奔绱堕敓?`examples/road_follow_widths.json` 閿?`half_widths` 鐎涙顔岄妴鍌欑瑏閸﹀牓顣╅敓?`k_d=6`閵嗕梗max_hold_decisions=40`閵嗕梗recovery_u=0.85`閵嗗倷绶烽幑顔款嚉閸掑棙鏁?`docs/control/road_autopilot.md`閿涘瞼顑囨稉澶嬵偧閺佹潙婧€鐏忔繆鐦＃鏍偧閹存劕濮涢敍灞肩瑏閸﹀牐娉曠痪鑳吀閿?78.9251 缁夋帇鈧胶顑囨稉鈧崥宥冣偓浣藉磸閸︽澘鎶氶崡鐘崇槷 1.46%閵嗗倸澧犳稉銈嗩偧閸︺劎顑囨禍灞芥箑娑撱垹銇戦柆鎾圭熅閿涘本婀￠梻纾嬬殶閺佺绻冮幒褍鍩楅崳銊ｂ偓鍌涱劃鐠佹澘缍嶆稉宥堝厴閹恒劎鐣婚崥灞肩闁板秶鐤嗛惃鍕灇閸旂喓宸奸敓?
- **GP 濡€崇础 RGB 闁捁鐭?PD 閻ㄥ嫭婀伴張鍝勵槻閻滅増绁寸拠鏇炲嚒鐎瑰本鍨氶敍鍫ャ€嶉惄顔跨鐠愶絼姹夌涵顔款吇閿涘鎷?* 娑撳鐖堕弮鐘绘付闁插秴顦查崡鏇犲閿?PD閿涘瞼娲块幒銉ょ矤 P0 瀵偓婵鈧倷绗傞敓?78.9251 缁夋帇鈧胶顑囨稉鈧崥宥呮嫲 1.46% 娑撹櫣绮嶉崨妯哄瀻閺€顖濐唶瑜版洩绱濋張顒佹簚閸忚渹缍嬮幋鎰摋閺堫亜婀銈囨鐠佽埇鈧繄8 閿?PD 閾诲秴鎮庨崥搴ｆ畱閻喍姹夌拠顓㈢叾閺佸牊鐏夋禒宥夋付閸楁洜瀚宀冪槈閿?
- `docs/control/speed_control.md` 閿?120.26 缁夋帪鎷?/7183 閼藉婀寸敮褎娼甸敓?Time Trial 閻ㄥ嫰鈧喎瀹抽崡蹇氱殶閺傝顢嶉敍灞藉綗鐎涙ü璐熺€靛湱鍙庨弶鎰灐閵嗗倹婀板▎鈩冩拱閺堝搫顦插ù瀣舵嫹鐠併倓绮庡☉澶婂挤 GP 闁捁鐭?PD閿?
- **閺堫剚婧€缁傝崵鍤庡Λ鈧弻銉ュ嚒鐎瑰本鍨氶敓?* 娴犲氦顕氶幓鎰唉娑撳瓨妞傞崝鐘烘祰闁捁鐭惧Ο鈥虫健閿涘奔濞囬悽銊︽拱閿?V8閵嗗倸婀?14 瀵姴甯敓?RGB 閺侊絽娴樻稉濠傚瀻閸掝偄鍨垫慨瀣楠炴儼绻嶇悰灞艰⒈鐠侯垽绱? 瀵姴绶遍崚鐗堟煀妞存粓浜剧捄顖濐潎濞村绱濋崗鏈佃厬 3 瀵姳绔撮弬鍦纯鐞涘奔绔撮弬纭呮祮閸氭埊鎷? 瀵姴涔忛崣宕囨祲閸欏秲鈧倸鍙鹃敓?9 瀵姵妫ら弬浼寸煘闁捁鐭剧憴鍌涚ゴ閵嗗倹鐗遍張顒€鎯堥柅鍡氼攽閵嗕礁绱撶敮绋挎簚閺咁垰鎷版稉瀛樻閹搭亜娴橀敍宀勨偓鎰炊闁插秶鐤嗛敓?D 妞よ鐥呴張澶庣箾缂侇厼宸婚崣璇х礉娴犲懓鐦夐弰搴㈠复閸欙絽褰叉潻鎰攽閵嗗倸褰熼敓?`SupervisedLearning/log` 閿?1,039 閿?BMP 閸忋劑鍎存稉澶愨偓姘朵壕閻╃鎮撻敍灞肩瑝閼宠姤浠径宥堝磸閸︿即顤侀懝璇х礉娑撳秴褰查悽銊ょ稊闁捁鐭?PD 妤犲本鏁归梿鍡嫹?
- **閸氬牊鍨氶柆鎾圭熅鐎圭偞绁撮敓?* 瀹革箑浜搁妴浣哥湷娑擃厹鈧礁褰搁崑蹇庣瑏缂佸嫰浜剧捄顖氭倗鏉╃偟鐢绘潏鎾冲弳 6 濞嗏槄绱濇＃鏍劄 `u` 閸掑棗鍩嗛敓?閿?.52閿?0.02閿?0.87閵嗗倸涔忛崑蹇曠矋鏉堟挸鍤惃鍕瘻闁款喖绨崚妤佹Ц `1,33,1,33,1,33`閿涘奔绲炬潻鐐电敾鏉烆剙鎮滈柌蹇擃潗缂佸牏瀹?閿?.52閵嗗倽顕㈤棅瀹犲鐠囪褰囬懘澶婂暱閹稿鏁敍灞肩窗閹跺﹨娴嗛崥鎴滆厬閻ㄥ嫭婢楅柨顕€妫块梾鏃囶嚖閸掋倓璐熼崶鐐搭劀閿?

##### 12.9.2 P0閵嗏偓娣囶喗顒滅拠顓㈢叾閸忋儱褰涢惃鍕啍妤傛ê鑻熷铏圭彌閸欘垰顦插ù瀣唨閿?

1. `external/audio-output-test/in_game_audio_demo.py` 閿?619 鐞涘奔濞囬敓?`capture_gray(size=(160,240))`閿涘畭observation.resize_nearest` 閹恒儱褰堥惃鍕Ц鐎瑰鈧線鐝敍宀冾嚉鐠嬪啰鏁ょ€圭偤妾悽鐔稿灇閿?240閵嗕礁顔?160 閻ㄥ嫬娴橀妴淇? 閿?`frame_size=[240,160]`閿涘畭observation_shape=[160,240]`閵嗗倻骞囬敓?CNN 閻ㄥ嫯鍤滈柅鍌氱安濮圭姴瀵查崗浣筋啅闁挎瑨顕よぐ銏㈠Ц闁俺绻冮敍灞界箑妞ょ粯妯夊蹇旀焽鐟封偓閵嗗倷鎱ㄥ锝堢箻閸忋儲鏌婇崗銉ュ經閿涘本妫紒鎾寸亯娣囨繄鏆€閸樼喓澧楅張顒佺垼鐠佸府鎷?
2. 濮ｅ繑顐兼禒鍛村櫚娑撯偓瀵姴甯敓?RGB閿涘本鏌囩懛鈧?`rgb.shape == (160,240,3)`閿涘瞼娲块幒銉ょ炊缂佹瑩浜鹃敓?PD閵嗗倻鏁辩拠銉︽殶缂佸嫯鐨熼悽銊┿€嶉惄顔炬畱 `observation.rgb_to_gray`閿涘本鏌囩懛鈧悘鏉垮閿?`(160,240)`閿涘矂娅庨敓?255 閸氬孩鐎敓?V8 瀵娀鍣?`[1,1,160,240]`閵嗗倷绗夋潪顒傜枂閿涘奔绗夐柌宥咁槻閹搭亜娴橀妴鍌欑箽閻ｆ瑧婀￠敓?RGB閵嗕礁鎶氶崣鏋偓浣瑰瘻闁款喓鈧椒鍞▎鈥虫嫲閸楁洝鐨熼弮鍫曟寭閺冨爼妫块幋鐐解偓鍌氱秼閸撳秴鍙嗛崣锝呭瀻瀵偓閿?READ 閿?SHOT閿涘本鏁兼稉鍝勬倱娑撯偓閸欘亣顕?Lua 閸ョ偠鐨熸潻鏂挎礀閹搭亜娴樼€电懓绨查惃鍕彥閻撗嶇礉閹存牠鐛欑拠浣稿絿閸ユ儳澧犻崥搴℃姎閸欒渹绗屾禒锝嗩偧閻╃鎮撻敍宀勬晩娴ｅ秵鐗遍張顑挎丢瀵啫鑻熺拋鈩冩殶閿?
3. **缁傝崵鍤庣亸鍝勵嚟閸ョ偛缍婇惃鍕棘閻撗嶆嫹?*閵嗏偓瀹歌尙鏁ら惄绋挎倱閺夊啴鍣?`bc_model_v8.pt`閿涘湯HA256 閸撳秶绱?`ed4c825717eb`閿涘鈧竼PU閵嗕躬val 濡€崇础閿涘苯婀?`run_09.npz` 閿?`run_10.npz` 娑撳﹥鐦潏鍐╂＋鐏忓搫顕柌宥夊櫚閺嶈渹绗岄崢鐔烘晸閻忔澘瀹抽敓?,662 鐢傝厬 671 鐢冨З娴ｆ粍鏁奸崣姗堢礄40.37%閿涘鈧倷绮庣拋锛勬埂閿?mask 鐏炵偘绨?1/17/33 閿?1,634 鐢嶇礉娑撳骸鎮撶敮褏婀℃禍鐑樺瘻闁款喕绔撮懛瀵告畱閺佷即鍣洪敓?883閿?4.04%閿涘绗傞崡鍥殾 1,170閿?1.60%閿涘鈧倽绻栭弰顖滎瀲缁惧灝濮╂担婊€绔撮懛瀵稿芳閿涘奔绗夐懗鑺ュ腹閺傤厼鐣挧娑氬芳閹存牞顕㈤棅鍐叉嚒娑擃厾宸奸妴鍌欐叏濮濓絽鎮楅柌宥嗙ゴ B 閿?C閿涘苯宸婚敓?3/102 閸欘亙缍旂拠濠冩焽閸欏倽鈧喛鎷?
4. 閸忓牅姘︽禒妯侯啍妤傛ǜ鈧礁涔忛崣宕囶儊閸欐灚鈧礁鎮撶敮褋鈧胶宸遍弫鐗堝祦濞村鐦崣濠佹叏濮濓絽鎮楅敓?V8 閸楁洝鐭鹃崣顏囶嚢閸忋儱褰涢妴鍌濈箾閿?RGB 閸欘垰婀?60 缁夋帞婀℃禍楦跨槸鐠烘垳鑵戦崥灞绢劄閻ｆ瑥鐡ㄩ敍灞肩瑝闂団偓鐟曚焦鏌婃晶鐐额唲缂佸啯鏆熼幑顕嗘嫹?

##### 12.9.3 P1閵嗏偓閸欏矁鐭鹃獮鎯邦攽閸掋倖鏌囬敍灞藉帥鐠佹澘缍嶉崘宥呮儙閿?

瀵ら缚顔呴幓鎰返 `--advisor v8|road-pd|hybrid`閵嗕梗--shadow-pd`閵嗕梗--player-feedback on|off` 閿?`--mute`閵嗗倿绮拋銈囨暏 V8 閸欐垵鍤崐娆撯偓澶婄紦鐠侇噯绱漃D 閸︺劌鎮楅崣鎷岊唶瑜版洩绱濇稉宥呭閸濆秶甯虹€硅翰鈧倸顦查悽銊﹀妳閻儰绗岀拋锛勭暬濡€虫健閿涘瞼顩﹀銏犳儙閸斻劑妲﹂崣瀣畱閼奉亜濮╂す楣冣敀閸忋儱褰涢妴渚€鏀ｅ銉λ夐幒銉ｂ偓浣藉綅閸楁洝鍓奸張顑锯偓浣稿晸闁款喗鍨ㄩ懛顏勫З閹恒儳顓搁敓?

| 濡€虫健 | 鐎圭偟骞囬崣濠囩崣閿?|
|---|---|
| V8 | 閸ュ搫鐣鹃弶鍐櫢楠炴儼鐨熼敓?eval閿涘本瀵?checkpoint 娑擃厾娈?`class_masks` 閺勭姴鐨?1 閻╃顢戦敓?7 閸欑鎷?3 瀹革负鈧倷绻氶悾娆庣瑏缁粯顩ч悳鍥ф嫲缁楊兛绔撮妴浣侯儑娴滃苯鎮曞顔尖偓绗衡偓鍌滅埠娑撯偓闁插洨鏁ら崣铏劀瀹革箒绀嬮敍瀹峴_v8=P(17)-P(33)`閿涘奔绗?12.2 閻ㄥ嫭妫粭锕€褰块惄绋垮冀閵嗗倻娲跨悰宀勩€忛張澶屽缁斿鐦夐幑顕嗘嫹?|
| 闁捁鐭?PD | 濮ｅ繐鐪崚娑樼紦娑撯偓娑擃亝瀵旀稊鍛畱 `RoadFollower(config, half_widths)`閿涘矁绻涚紒顓＄殶閿?`update(rgb, {})`閵嗗倿顩婚悧鍫濆涧閻劏顫嬬憴澶嬪妳閻儻绱漙terrainType` 缁涘浠村ù瀣╃矌娴ｆ粏鐦庢导甯礉濞夈劍妲戞稉搴ｇ矋閸涙ê鎯庨悽銊ㄥ磸閸︿即浠村ù瀣划婢跺秶娈戦悧鍫熸拱閺堝妯婂鍌樷偓鍌濐唶閿?`u, fresh, mode, confidence, e_lat, target_offset, derivative, recovery, mask`閵嗗倽顕㈤棅瀹狀嚢閸欐牞绻涚紒顓犳畱 `u`閿涘苯褰稿锝呬箯鐠愮噦鎷?|
| 閺冨爼妫跨€靛綊缍?| 闁捁鐭?PD 閸樼喎顫愬顔煎瀻閿?4 濞撳憡鍨欑敮褌璐熸稉鈧銉ｂ偓鍌涘瘻鐢冨娇闁插洦鐗遍敍宀冾唶瑜版洖鐤勯梽鍛存？闂呮柣鈧倿鍣告径宥呮姎鐠哄疇绻冮敍宀冩硶鐏炩偓閵嗕礁鈧帡鈧偓閵嗕焦娈忛崑婊冩倵闁插秶鐤嗛妴鍌烆浕閻楀牆缍嬮梻鎾閸嬪繒顬?4 鐢勬闁插秶鐤嗗顔煎瀻閸樺棗褰堕獮鑸电垼鐠佸府绱濈粵澶婄窡鏉╃偟鐢婚張澶嬫櫏鐢冩倵閸愬秷顔€ PD 閸欏倷绗岄崚銈嗘焽閵嗗倽瀚㈢憰鍡欐磰婢额亙缍嗛敍灞藉帥閺€纭呯箻闁插洦鐗遍幋鏍瀲缁惧潡鐛欑拠浣瑰瘻鐎圭偤妾敮褍妯婅ぐ鎺嶇閸栨牜娈戝顔煎瀻閵嗗倷绗夐崣顖氭躬娑撱垹鎶氶弮鍓佹纯閹恒儱顦查悽銊ュ斧婢х偟娉敓?|
| 閺堝鏅ラ敓?| 娴犲懎鍘戠拋姝岀箾缂侇厽鏌婃ご婧库偓浣虹枂娣団€冲閸氬牊鐗搁惃鍕潎濞村寮稉搴涒偓鍌氬斧閹貉冨煑閸ｃ劌褰插▽璺ㄦ暏閺冄勬煙閿?40 濞嗏槄绱濈拠顓㈢叾缁備焦顒涢敓?`held` 閿?`lost_straight` 閸欐垶鏌婂楦款唴閿涘瞼鐝涢崡鎶解偓鈧敓?V8 閸掋倖鏌囬妴鍌氬冀妫ｅ牏宸辨径鍙樼瑢閻喎鐤勯弶楣冩暛閸掑棗绱戞径鍕倞閿?|

**缁楊兛绔撮悧鍫ｇ€洪崥鍫モ偓鏄忕帆**閵嗏偓閸忓牆婀崥灞肩濞堜絻绻涢敓?RGB 娑撳﹨顔囬敓?V8閵嗕線浜鹃敓?PD 娑撳氦鐎洪崥鍫滅瑏娑擃亜鈧瑩鈧鈧繄8 濮掑倻宸奸敓?PD 鏉烆剙鎮滈柌蹇撳礋娴ｅ秳绗夐崥宀嬬礉闁灝鍘ら惄瀛樺复濮瑰倸閽╅崸鍥モ偓鍌氱磻閸欐垿妯佸▓闈涘帥鐠囨洑绗呴崚妤勵潐閸掓瑱绱濋悽銊у缁斿澧栧▓纰夋嫹鐎规艾鑻熼崘鑽ょ波闂冨牆鈧》鎷?

1. 娑撱倛鐭剧粙鍐茬暰閸氬苯鎮滈弮璁规嫹鐠併倛顕氶弬鐟版倻閵嗕揪D 鐠囦焦宓佹稉宥堝喕閺冭埖閮ㄩ悽銊ゆ叏濮濓絽鎮楅敓?V8 鐟欏嫬鍨敓?
2. 娑撱倛鐭鹃弰搴嫹瀹革箑褰搁惄绋垮冀閺冭埖娈忕紓鎾冲絺婢瑰府绱濇稉瀣╃閺堝鏅ョ敮褔鍣搁崚銈呰嫙鐠佹澘缍嶉崘鑼崐閵嗗倽瀚㈡稉鈧弬瑙勬绾喚娲跨悰灞烩偓浣稿綗娑撯偓閺傝妲戠涵顔挎祮閸氭埊绱濋崡鏇犲鐠佹澘缍嶅銈囪閸掑棙顒犻敍宀勵浕閻楀牅瀹抽弳鍌滅处閵嗗倹瀵旂紒顓炲暱缁愪椒绗夌粔顖氬竾濞戝牊浼呴敓?
3. V8 娑撳稄鎷风€规碍妞傞敍灞肩矌閿?PD 鏉╃偟鐢婚崣顖炴浆閵嗕浇娴嗛崥鎴﹀櫤鐡掑懓绻冨鈧崣鎴︽肠绾喖鐣鹃惃鍕繁鏉烆剟妲囬崐绗衡偓浣风瑬 V8 閺堫亝妲戠涵顔芥暜閹镐礁寮介崥鎴炲灗閻╃顢戦弮璺哄帒閿?PD 鐞涖儱鍘栨潪顒€鎮滈崐娆撯偓澶堚偓鍌氬礋鐢冪毞瀹勮埇鈧礁銇戦崢濠氫壕鐠侯垱鍨ㄩ懘澶婂暱闂傛挳娈稉宥呯繁鐟欙箑褰?Straight閿?
4. 閺堚偓閸氬孩瀵滈悳鈺侇啀閸欏秹顩崘鍐茬暰閺勵垰鎯佸鈧崣锝冣偓鍌氬嚒缂佸繐鎮撻崥鎴濇皑闂堟瑩绮妴鍌溓旂€规艾娲栧锝勭瑬閻溾晛顔嶆禒宥呮躬鏉烆剙鎮滈幍宥堫嚛 Straight閵嗗倽瀚㈡潏鎾冲弳缂傚搫銇戦敍灞芥儙閻劌寮芥＃鍫㈡畱濡€崇础闂堟瑩绮獮鎯邦唶瑜版洏鈧倽顕㈤棅鍐叉儙閸斻劌澧犳径宥嗙壋瑜版挸澧犻崐娆撯偓澶涚礉閸欐牗绉峰鎻掋亼閺佸牏娈戠拠閿嬬湴閿?

##### 12.9.4 P2閵嗏偓鐟欏棜顫庢稉搴ゎ嚔闂婂啿鍨庡鈧拫鍐ㄥ

- 鐟欏棜顫庨惄顔界垼閿?15 Hz閿涘本鐦?4 娑擃亝鐖堕幋蹇撴姎閺囧瓨鏌婃稉鈧▎甯嫹閿熷€燁嚔闂婅櫕鎸遍弨淇扁偓浣稿枎閸楁潙鎷伴棃娆撶叾閺堢喖妫块悡褍鐖堕弴瀛樻煀閵嗗倷濞囬悽銊╂姜闂冭顢ｉ棅鎶筋暥瀹搞儰缍旂痪璺ㄢ柤閿涘奔绮庢穱婵堟殌閺堚偓閺傜増婀侀弫鍫㈠Ц閹緤绱濈粋浣诡剾閸︺劏顫嬬憴澶婃儕閻滎垰鍞寸粵澶婄窡 TTS閿?
- **1 缁夋帗妲搁惄鎼佸仸娑撱倖顐肩€圭偤妾拠顓㈢叾鐠ч攱鎸遍惃鍕付鐏忓繘妫块梾鏃撴嫹?* 娴ｈ法鏁ら崡鏇＄殶婢ф瑩鎸撻敍灞肩瑝閹稿鏆ｇ粔鎺曠枂鐠?閿?閿熸枻鎷风粚娲＝娑撴柨鍠庨崡瀵哥波閺夌喐妞傞崣顖滅彌閸楄櫕鎸遍幎銉︽箒閺佸牊鏌婃禍瀣╂閵嗗倸澧犳稉鈧弶鈥崇毣閺堫亞绮ㄩ弶鐔告娑撳秴绶遍崣鐘虫尡閹存牗鍩呴弬顓溾偓鍌氬嚒鏉╁洦婀″楦款唴娑撳秷藟閹绢叏绱濋梹璺ㄦ纯闁挸褰叉禒銉ュ弿缁嬪鐣ㄩ棃娆嶁偓鍌欎簰濮濄倖娴涢敓?12.8 閻ㄥ嫬閽╅崸鍥暥閻滃洭妾洪崚璁规嫹?
- 鐠佹澘缍嶉柌鍥ㄧ壉閵嗕椒琚辩捄顖涘腹閻炲棎鈧礁鈧瑩鈧鈧焦濮傞崚璺哄斧閸ョ姰鈧礁鐤勯梽鍛版崳濮濄垹锛愰崣濠勫负鐎硅埖瀵滈柨顔煎綁閸栨牓鈧倸鍨庨崚顐ｅГ閸涘﹥婀佹竟鏉挎嫲闂堟瑩鐓堕弮鍓佹畱閹恒劎鎮?Hz閵嗕礁鎶氶梻鎾閸掑棗绔烽妴涓矰 閺堝鏅ョ憰鍡欐磰閻滃洢鈧礁鈧瑩鈧鍤﹂崙鍝勶紣瀵ゆ儼绻滄稉顓濈秴閺侀绗?P95閵嗗倹瀵滈崥灞绢劄瑜版洟鐓堕弽绋跨杽鐠ч攱鎸遍梻鎾閿涘奔绗夐悽銊嚞濮瑰倹妞傞梻鏉戝晪閸忓懎锛愰棅鐐解偓鍌氭礀瑜版帗绁寸拠鏇€忕憰鍡欐磰閹绢參鐓舵稉顓炲綁閸氭垯鈧胶甯虹€硅泛鍑￠崫宥呯安閸滃矁顕㈤棅鎶芥▎婵夌偞妞傜憴鍡氼潕娴犲秵瀵旂紒顓熸纯閺傚府鎷?

##### 12.9.5 P3閵嗏偓娣囨繄鏆€娑撳绮嶉惇鐔舵眽鐎圭偤鐛欓敍灞藉礋閻欘剙鍨介弬顓＄€洪崥鍫滅幆閿?

| 缂佸嫬鍩?| 閻喍姹夐弶鈥叉 | 閻╊喚娈?|
|---|---|---|
| A | 閻喍姹夐悪顒傜彌妞归箖鈹掗敍灞藉弿缁嬪娼ら棅绛圭礉閸氬骸褰撮柌鍥ㄧ壉 | 瀵よ櫣鐝涙稉顏冩眽閸╄櫣鍤?|
| B | 娣囶喗顒滅亸鍝勵嚟閿?V8 娴滃娆㈢拠顓㈢叾閿涘奔绗夋笟婵囧祦閻溾晛顔嶉幐澶愭暛閹舵垵鍩?| 濞村鍣虹敮姝岊潐鐠囶參鐓舵潏鍛И閺佸牊鐏?|
| C | 閿?B 閻╃鎮撻敓?V8 娴滃娆㈢拠顓㈢叾閿涘苯濮為悳鈺侇啀閹稿鏁崣宥夘洯 | 闂呮梻顬囬崣宥夘洯鐢附娼甸惃鍕杻閿?|

娑撳绮嶉崸鍥у讲閸氬骸褰存潻鎰攽 PD 楠炴儼顔囪ぐ鏇礉娑撳秵鏁奸崣妯瑰瘜鐎圭偤鐛欓幓鎰仛閵嗕经閵嗕竼 閿?Straight 閸婃瑩鈧娼庨悽鍗炴倱娑撯偓婵傛膩閸ㄥ娴嗛崥鎴濆煂閻╃顢戦惃鍕Ц閹浇娴嗛幑顫獓閻㈢噦绱濋敓?C 娓氭繃宓佺€圭偤妾幐澶愭暛閸愬啿鐣鹃弰顖氭儊閹舵垵鍩楅妴鍌炰紥閿?12.8 閿?60 缁夋帟鐦捄鎴欌偓涓凚C/BCA/CAB 鏉烆喗宕查妴浣烘祲閸氬矁鎹ｉ悙鐟板挤閻欘剛鐝涢崷鐗堢垼閺嶅洦鏁為妴鍌涘Г閸涘﹪鈧劕鐪紒鎾寸亯閵嗕浇顕ら幎銉ｂ偓浣圭础閹躲儯鈧焦褰侀崜宥夊櫤閸滃矁绻樻惔锔肩礉娑撳秷鍏橀棃鐘插弿缁嬪娼ゆ妯垮箯瀵版ぞ缍嗙拠顖涘Г閿?

**閾诲秴鎮庨崡鏇犲妤犲本鏁归敓?* 缁傝崵鍤庨崷銊ユ倱娑撯偓閹电绻涢敓?RGB閵嗕礁鎮撴稉鈧弽鍥ㄦ暈閸滃瞼娴夐崥宀勬妫版垳绗呭В鏃囩窛 V8閵嗕赋D閵嗕浇鐎洪崥鍫㈡畱閺傜懓鎮滈崨鎴掕厬閵嗕礁寮介崥鎴ｎ嚖閹躲儯鈧焦绱″顖樷偓浣界箖閺呮碍褰佺粈鎭掆偓浣稿暱缁愪礁鎷伴梽宥囬獓濞嗏剝鏆熼妴鍌濆閾诲秴鎮庨崙蹇撶毌鐠囶垱濮ゆ稉鏃€鐥呴張澶婎杻閸旂姵绱″顖涘灗閹泛瀵查幓鎰闁插骏绱濋崘宥呯暔閿?C 閻ㄥ嫰鍘ょ€电懓顦插ù瀣剁礉閸欘亜鍨忛敓?`v8` 閿?`hybrid`閿涘奔绻氶幐浣瑰瘻闁款喖寮芥＃鍫濈磻閸氼垬鈧浇鐨熼幑銏犲帥閸氬酣銆庢惔蹇嬧偓鍌氬涧閺堝鐤勯梽鍛粹敋妞规儼绻樻惔锔跨瑢閹垹顦茬悰銊у箛娑撳秹鈧偓濮濄儰绗栭幓鎰仛鐠愩劑鍣洪弨鐟版澖閺冭埖澧犻懓鍐閺€褰掔帛鐠併倕鈧鈧倹婀崑姘跺帳鐎电懓顦插ù瀣閿涘奔绗夐懗鐣屾暏 A/B/C 婢规壆袨 PD 閹绘劕宕屾禍鍡涒敋妞规儼銆冮悳甯嫹?

**娑撳鐖舵禍銈勭帛妞ゅ搫绨?*閵嗏偓閸忓牊褰侀敓?P0 閸ョ偛缍婄紒鎾寸亯閸欏﹪鈧倻鏁ゆ禍搴㈡拱閿?PowerShell 閻ㄥ嫬褰х拠鏄忕槸鐠烘垵鎳℃禒銈忕礉閸愬秳姘?P1/P2 閻ㄥ嫬寮荤捄顖氭礀閺€鎯ф嫲閻喍姹夐幙宥勭稊閸椻槄绱濋張鈧崥搴㈡殻閿?P3 閻ㄥ嫰鈧劕鐪弮銉ョ箶閵嗕礁缍嶉棅鐐解偓浣瑰瘹閺嶅洩銆冩稉搴㈡Ц閸氾箑鎯庨悽銊ㄧ€洪崥鍫㈡畱缂佹捁顔戦妴鍌滃箛闂冭埖顔屽▽鈩冩箒閺€鐟板З鏉╂劘顢戞禒锝囩垳閹存牗娼堥柌宥忕礉閻喍姹夊ù瀣槸閸滃矁鐎洪崥鍫熸暪閻╁﹤娼庡鍛寸崣鐠囦緤鎷?

#### 12.9.6 P0 閹笛嗩攽缂佹挻鐏夐敓?026-12-13閿?

**瀹歌弓鎱ㄥ锝咁啍妤傛﹫鎷?* `external/audio-output-test/in_game_audio_demo.py` 娑撳秴鍟€鐠嬪啰鏁?`capture_gray(size=(160,240))`閿涙稒鏁兼稉鐑樼槨濞嗏€冲涧閸欐牔绔村鐘插斧閿?RGB `(160,240,3)`閿涘瞼鏁?`observation.rgb_to_gray` 瀵版鍩?`(160,240)`閿涘瞼娲块幒銉ヤ粵 V8 瀵娀鍣洪妴淇檖redict()` 閻滄澘婀弰鎯х础閹锋帞绮?`(240,160)` 閹存牕鍙剧€瑰啴娼?`OBSERVATION_SHAPE` 鏉堟挸鍙嗛妴鍌涙＋缂佹挻鐏夐惄顔肩秿娣囨繄鏆€閿涘瞼绮烘稉鈧憴鍡曡礋 **pre-P0**閿涙稒鏌婇弮銉ョ箶閿?`entry_version=p0_gray240x160_single_capture`閿?

**閸氬苯鎶氭稉搴ｅ繁閺佺増宓侀敓?* 濮ｅ繑顐奸崣鏍ф禈閸撳秴鎮楅崥鍕嚢娑撯偓濞嗭紕濮搁幀渚婄幢`capture_reason()` 濡偓閿?RGB 瑜般垻濮搁妴浣峰敩濞嗏€冲綁閸栨牓鈧礁鎶氶崣宄扳偓鎺椻偓鈧?閸嬪繐妯婇妴浣哄Ц閹胶宸辨径渚库偓鍌炵帛閿?`--max-capture-frame-skew 0`閿涙稐绗夐崥鍫熺壐閺嶉攱婀伴敓?`type=capture_mismatch` 楠炴儼顓搁弫甯礉娑撳秷绻橀敓?V8 閹恒劎鎮婇妴鍌涙煀閿?`--save-rgb-every N` 閸欘垰婀惇鐔舵眽鐠囨洝绐囬弮鏈电箽鐎涙ê甯敓?RGB PNG閿?

**缁傝崵鍤庣亸鍝勵嚟閸ョ偛缍婇敓?* 閺傛澘顤?`SupervisedLearning/p0_size_regression.py`閿涘苯婀?`run_09/10` 閿?1,662 鐢傜瑐濮ｆ棁绶濋弮褍鏄傜€甸潻绱檂resize_nearest(gray,(160,240))` 閿?240鑴?60閿涘绗岄崢鐔烘晸 160鑴?40閿?

- 閸斻劋缍旈弨鐟板綁 **671/1,662閿?0.373%閿?*閿?
- 娑撳海婀℃禍鐑樺瘻闁款喕绔撮懛杈剧窗閸樼喓鏁?**1,170/1,634閿?1.603%閿?*閿涘本妫亸鍝勵嚟 **882/1,634閿?3.978%閿?*閿?
- 娑撳簼绗傚〒绋垮棘閿?883 閻╃妯?1閿涘本娼甸敓?mask 鏉堝湱鏅径鍕倞閿涙稒鏌熼崥鎴濇嫲闁插繒楠囨稉鈧懛杈炬嫹?
- 缂佹挻鐏夐敍姝歋upervisedLearning/audio_eval/p0_size_regression.json`閿?

**閸楁洖鍘撳ù瀣槸閿?* `SupervisedLearning/p0_checks.py` 鐟曞棛娲婂锕€褰搁弰鐘茬殸閵嗕阜GB/閻忔澘瀹宠ぐ銏㈠Ц閵嗕焦妫?bug 瑜般垻濮搁妴浣哄繁 RGB閵嗕椒鍞▎鈥冲綁閸栨牓鈧礁鎶氶崑蹇嬧偓浣哄繁婢惰京濮搁幀浣告嫲闁挎瑨顕よぐ銏㈠Ц閹锋帞绮烽敍灞藉弿闁劑鈧俺绻冮妴淇檌n_game_audio_demo.py --self-test` 娑旂喖鈧俺绻冮敍灞借嫙閺傛澘顤?`left_right_mapping` 閿?`shape_checks`閿?

**P0 妫ｆ牗顐奸悜鐔哥ゴ缂佹挻鐏夐敍鍫濄亼鐠愩儻绱濆韫叏婢跺秴鍙嗛崣锝忕礆閿?* 2026-12-13 閿?`p0_smoke_60s` 鏉╂劘顢?134 缁夋帪绱漙decisions=0`閿涘畭capture_mismatches=1381`閿涙瓪frame_skew_2=1197`閵嗕梗frame_skew_3=178`閵嗕梗frame_skew_4=6`閵嗗倸甯崶鐘虫Ц閺冄呮畱 `SHOT` 閿?`READ` 閺勵垯琚卞▎锛勫缁斿娲栫拫鍐跨礉閹搭亜娴橀崪灞芥彥閻撗傜闂傚瓨甯规潻娑楃啊 2閿? 鐢嶇幢娑撱儲鐗?`--max-capture-frame-skew 0` 閹跺﹥澧嶉張澶嬬壉閺堫剟鍏樻稉銏犵磾閵嗗倽顕氶惄顔肩秿娣囨繄鏆€娑撳搫銇戠拹銉唶瑜版洩绱濇稉宥勭稊閿?P0 閺佺増宓侀敓?

**娣囶喖顦查敓?* 閸欘亣顕?Lua 閺傛澘顤?`SHOTREAD` 閸涙垝鎶ら敍灞芥躬閸氬奔绔撮敓?frame 閸ョ偠鐨熼柌灞藉帥 `emu:screenshot`閿涘苯鍟€鏉╂柨娲栭崥灞肩鐢呮畱 `snapshot(request)`閿涙备ython 閿?`capture_rgb_same_frame()` 缁涘鍩呴崶鐐瀮娴犺埖娲块弬鏉胯嫙鐠囪褰囬敓?RGB閿涘奔绗夐崘宥呭瀻瀵偓閿?`READ` 閿?`SHOT`閵嗕繖capture_reason()` 娴犲秳绻氶悾娆欑礉閻劋绨Λ鈧敓?RGB 瑜般垻濮搁妴浣峰敩濞嗗府鎷烽敓钘夋姎閸欓宸辨径杈╃搼閿?

**瑜版挸澧犻崫鍫濈瑖閿?*
- `in_game_audio_demo.py` SHA256 `eb504e48閿?ff72976`閿涘湧1閿?
- `p0_checks.py` SHA256 `826bb948閿?84e91`
- `p0_size_regression.py` SHA256 `9cf5632f閳ヮ泧897b4f`
- 閺堫剙婀寸悰銉ょ `audio_eval/audio_branch_local.patch` 瀹稿弶娲块弬甯嫹?

**P0 婢跺秵绁撮柅姘崇箖閿?026-12-13閿涘鎷?* `p0_smoke_60s_v2`閿?,086 濞嗏€冲枀缁涙牭鎷?4.76 缁夋帇鈧礁鐤勯敓?12.81 Hz閿涙矖capture_mismatches=0`閿涘苯鍙忛敓?`capture_frame_skew=0`閿涙被GB 瑜般垻濮搁崗銊╁劥 `(160,240,3)`閿涘瞼浼嗘惔锕€鍙忛敓?`(160,240)`閿涘奔鍞▎鈥冲弿閿?0閿涘畭entry_version` 閸忋劑鍎村锝忔嫹閵嗗倷绻氱€涙ü绨?73 瀵姴甯敓?RGB PNG閵嗗倿娼ら棅铏侀敓?`spoken_requests=0` 缁楋箑鎮庢０鍕埂閵嗕繄8 娑撳骸鎮撶敮褏甯虹€硅埖瀵滈柨顕嗙礄閿?1/17/33閿涘绔撮敓?**712/1,018閿?9.94%閿?*閿涘奔绗岀粋鑽ゅ殠閸樼喓鏁撻悘鏉垮 71.60% 閸氬矂鍣虹痪褋鈧倹妫╄箛妤€澹囬張顒婄窗`SupervisedLearning/audio_eval/20261213_p0_smoke_v2/`閵嗕揪0 闁俺绻冮敍宀冪箻閿?P1 閸欏矁鐭剧拋鏉跨秿閿?

#### 12.9.7 P1 閸欏矁鐭剧拋鏉跨秿瀹稿弶甯撮崗銉礄2026-12-13閿?

**閻欘剛鐝涢柆鎾圭熅 PD 瀹搞儰缍旈崠鐚存嫹?* 閹稿绗傚〒绋挎祼鐎规碍褰侀敓?`bab1c9d0ccebfbb0be517f9f21fd8f48a7c57d5b` 閸掓稑缂撻悪顒傜彌 worktree閿涙瓪external/prediction-road-pd`閵嗗倷濞囬敓?`prediction/src/road_follow.RoadFollower`閿涘矂鍘ら敓?`examples/road_race_controller.json`閿涘潉k_d=6, max_hold_decisions=40, recovery_u=0.85`閿涘鎷?`examples/road_follow_widths.json`閵嗗倷绗夐弨鍦箛閺堝顕㈤棅鍐蹭紣娴ｆ粌灏崪灞炬弓閹绘劒姘﹂弨鐟板З閿?

**閺傛澘顤冮崗銉ュ經閸欏倹鏆熼敓?*
- `--advisor v8|road-pd|hybrid`閿涘矂绮敓?`v8`閿?
- `--shadow-pd` / `--no-shadow-pd`閿涘矂绮拋銈呯磻閸氼垰鎮楅敓?PD閿?
- `--player-feedback on|off`閿涘矂绮敓?`off`閿?
- `--mute`閿涘牏鐡戦敓?`--no-speech`閿涘绱?
- `--speech-actions all|turns`閿涘矂绮敓?`turns`閿涘牓顩婚悧鍫濆涧閹绘劗銇氬锕€褰搁敍澶涚幢
- `--pd-config`閵嗕梗--pd-widths`閵嗕梗--pd-direction-threshold`閵嗕梗--pd-min-confidence`閵嗕梗--pd-strong-threshold`閵嗕梗--v8-margin-threshold`閿?

**V8 閸婃瑩鈧绱?* softmax 閸氬孩瀵?checkpoint 閿?`class_masks` 閺勭姴鐨犻敍娑氱埠娑撯偓閸欒櫕顒滃锕佺 `s_v8=P(17)-P(33)`閿涘苯鎮撻弮鎯邦唶閿?top1-top2 margin閿涙驳argin 娴ｅ簼绨梼鍫濃偓鍏兼閿?`uncertain`閿涘奔绗夐幎濠佺秵缂冾喕淇婇崡鏇炴姎瑜版捁娴嗛崥鎴嫹?

**闁捁鐭?PD閿?* 濮ｅ繐鐪幐浣风畽娑撯偓閿?`RoadFollower`閿涘奔浜掗崢鐔烘晸 RGB 鐠嬪啰鏁?`update(rgb, {})`閿涘牅绗夐敓?`terrainType`閿涙盯顩婚悧鍫濆涧鐟欏棜顫庨敍澶堚偓鍌濐唶閿?`u, fresh, mode, confidence, e_lat, target_offset, derivative, recovery, mask`閵嗗倹瀵滅敮褍褰垮Λ鈧弻銉╂？闂呮棑绱伴崑蹇曨瀲 4 鐢勬闁插秶鐤?`filtered`/`previous_error`/`lost` 閸滃苯顕遍弫鏉垮坊閸欒绱漙pd_streak=0`閿涘瞼鐡戞潻鐐电敾娑撱倓閲?4 鐢囨？闂呮柨鎮楅幍宥呭帒閿?PD 閸欏倷绗岄敍娌梖resh=False`閵嗕梗held`閵嗕梗lost_straight` 閸у洣绗夋禍褏鏁撻弬鏉库偓娆撯偓澶涙嫹?

**閾诲秴鎮庣拋鏉跨秿閿?* 閸氬本妞傞敓?`v8_direction`閵嗕梗pd_direction`閵嗕梗selected_direction`閵嗕梗hybrid_conflict`閵嗕梗suppressed_reason` 閿?`speech_mask`閵嗗倿顩婚悧鍫ｎ潐閸掓瑦瀵?12.9.3閿涙艾鎮撻崥鎴嫹鐠併倧绱遍弰搴嫹閻╃寮介幋鏍︾閺傚湱娲跨悰灞肩閺傜娴嗛崥鎴炴畯缂傛搫绱盫8 娑撳稄鎷风€规矮绗?PD 鏉╃偟鐢婚崣顖炴浆閵嗕梗|u|>=strong` 閺冭埖澧犻敓?PD閿涙稓甯虹€硅泛寮芥＃鍫濈磻閸氼垱妞傞敍宀€甯虹€硅泛鍑￠崥灞芥倻閹存牗瀵滈柨顔惧繁婢跺崬鍨棃娆撶帛閵嗗倿绮敓?`advisor=v8`閿涘D 閸欘亣顔囪ぐ鏇樷偓浣风瑝閺€鐟板綁娑撶粯褰佺粈鐚存嫹?

**P1 閻戠喐绁撮崨鎴掓姢閿涘牓娼ら棅绛圭礉閸欘亪鐛欑拠浣稿蓟鐠侯垵顔囪ぐ鏇礆閿?*

```powershell
$PY    = "D:\Anaconda\python.exe"
$REPO  = "E:\exchange-epfl\Machine_Learning\Project2\external\audio-output-test"
$STATE = "E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\mgba_start.state"
$OUT   = Join-Path $REPO "logs\in_game_audio\p1_shadow_60s"
Set-Location $REPO
New-Item -ItemType Directory -Force -Path $OUT | Out-Null

& $PY in_game_audio_demo.py `
  --output-dir $OUT `
  --state $STATE `
  --no-speech `
  --advisor v8 `
  --shadow-pd `
  --save-rgb-every 15 `
  --max-capture-frame-skew 0 `
  --duration 0 `
  --inference-hz 15
```

閿?60 缁夋帒鎮楁潏鎾冲弳 `end`閿涘苯寮介敓?`summary.json` 閿?`events.jsonl`閵嗗倿鍣搁悙鍦箙 `v8_direction`閵嗕梗pd_u/pd_fresh/pd_mode/pd_usable`閵嗕梗pd_frame_delta` 閸掑棗绔烽妴涔d_reset_count`閵嗕梗hybrid_conflict`閿涘奔浜掗敓?`pd_usable` 鐟曞棛娲婇悳鍥ㄦЦ閸氾箒鍐绘径鐔粹偓渚? 閸欘亪鐛欑拠浣筋唶瑜版洑绗岄弮鍫曟？鐎靛綊缍堥敍灞肩瑝閸嬫俺顕㈤敓?A/B閿?

### 13. V8+PD 閼奉亜濮╂す楣冣敀閸撳秶鐤嗘灞炬暪閿?026-12-13閿?

**閸樼喎娲滈敓?* 婵″倹鐏?V8+PD 閼奉亜绻侀柈鎴掔瑝閼崇晫菙鐎规艾绱戞潪锔肩礉鐏忓彉绗夐懗鍊燁唨閻╄弓姹夐崥顒€鐣犻惃鍕嚔闂婂啿缂撶拋顔衡偓鍌氭礈濮濄倕鍘涢崑姘卞缁斿娈戦崘娆撴暛閹貉冨煑鐎圭偤鐛欓敍宀嬫嫹閿?V8/闁捁鐭?PD 闂傤厾骞嗛懗钘夊閿涘苯鍟€缂佈呯敾 P1 閻ㄥ嫪姹夌猾璇叉躬閻滎垵顔囪ぐ鏇樷偓鍌濐嚉鐎圭偤鐛?*娑撳秴鐫橀敓?P1 閸欘亣顕伴崗銉ュ經**閿涘奔琚遍懓鍛）韫囨鍨庡鈧敓?

**閺傛澘顤冮崗銉ュ經閿?* `SupervisedLearning/v8_road_pd_drive.py`閿涘湯HA256 `02cae83c閿?5eab4`閿涘鎷?
- `--mode pd`閿涙艾褰ч悽銊╀壕閿?PD閿涘苯銇戦弫鍫熸 V8 fallback閿?
- `--mode fusion`閿涙瓪command = w_v8*S_v8 + w_pd*u_pd`閿涘矂绮拋銈嗘暭閿?`0.6/0.4`閿涘矂妲囬敓?0.15閿?
- `--mode v8`閿涙瓘8 閸楁洜瀚€靛湱鍙庨敓?
- `--pd-scale` 姒涙顓?`1.0`閿涘奔绻氶敓?`road_race_controller.json` 閻ㄥ嫬鍨庨弨顖氬棘閺侀绗夐崣姗堢幢閸欘亝婀侀弰鎯х础鐎圭偤鐛欓幍宥囩級閺€鎾呯幢
- `--pd-normalize-dt` 姒涙顓诲鈧崥顖ょ窗鐢囨？閿?5閿? 鐢勬閿?`4/frame_delta` 缂傗晜鏂?`k_d`閿涘奔绗夐崘宥嗙槨濮濄儲绔荤粚鍝勵嚤閺佸府绱遍梻鎾 閿? 閿?>8 閹靛秹鍣哥純顕嗙幢
- 娣囨繄鏆€ 0.3 缁夋帟娴嗛崥鎴︽閸掕绱遍弮銉ョ箶鐠佹澘缍?`source`閵嗕梗pd_u/pd_fresh/pd_mode`閵嗕梗pd_scale`閵嗕梗pd_effective_kd`閵嗕礁濮╂担婊冩嫲闁儲绁撮敓?

**濞村鐦い鍝勭碍閿?*

1. **閸忓牐绐?PD-only**閿涘矉鎷风拋銈変壕鐠侯垱膩閸ф鎷扮挧椋庡仯濮濓絽鐖堕敓?

```powershell
cd E:\exchange-epfl\Machine_Learning\Project2\SupervisedLearning

D:\Anaconda\python.exe .\v8_road_pd_drive.py `
  --mode pd `
  --v8 .\checkpoints\bc_model_v8.pt `
  --state "E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\mgba_start.state" `
  --max-seconds 600 --max-decisions 4000 `
  --log-dir .\log\v8_road_pd_pd_branchparams
```

2. 閿?PD-only 娑撳秴鍟€鏉╁洤瀹虫潪顒€鎮滈敍灞藉晙閿?**fusion**閿?

```powershell
D:\Anaconda\python.exe .\v8_road_pd_drive.py `
  --mode fusion `
  --w-v8 0.6 --w-pd 0.4 --threshold 0.15 `
  --v8 .\checkpoints\bc_model_v8.pt `
  --state "E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\mgba_start.state" `
  --max-seconds 600 --max-decisions 4000 `
  --log-dir .\log\v8_road_pd_fusion_6040_branchparams
```

3. 閸欘亝婀?V8+PD 閼崇晫菙鐎规艾鐣敓?閹恒儴绻?V8閿涘本澧犻崶鐐插煂 P1 閿?60 缁夋帡娼ら棅鍏呮眽缁婀悳顖濐唶瑜版洩绱遍崥锕€鍨崗鍫ｇ殶 PD 閺夊啴鍣?闂冨牆鈧吋鍨ㄩ弨鎯х磾閾诲秴鎮庨敍灞肩瑝閻劎娲稿ù瀣嚔闂婄鎷?

**閸掋倛顕伴敓?* 閿?`finished`閵嗕梗max_lap/max_cp`閵嗕梗source_counts`閵嗕梗pd_reset_count`閿涘奔浜掗敓?`decisions.jsonl` 閸椻€茬秶閸撳秶娈?`source` 閿?`pd_u`閵嗕揪D-only 婢惰精瑙︾拠瀛樻闁捁鐭惧Ο鈥虫健/鐠ч鍋ｉ梻顕€顣介敍姹窪-only 濮濓絽鐖堕敓?fusion 婢惰精瑙︾拠瀛樻 V8 閺夊啴鍣搁幋鏍€洪崥鍫ユ閸婂吋婀侀梻顕€顣介敍娑楄⒈閼板懘鍏樺锝呯埗閹靛秴鈧厧绶辨潻娑樺弳娴滆櫣琚崷銊у箚閿?

#### 13.1 妫ｆ牞鐤嗛幒褍鍩楃紒鎾寸亯娑撳簼鎱ㄥ锝忕礄2026-12-13閿?

- **PD-only閿涘牊妫悧鍫礉閺堫亙绱?terrainType閿?*閿?,894 濞嗏€冲枀缁涙牭绱漙pd=1,385`閵嗕梗v8_fallback=509`閿涙稒娓堕崥?lap=2閵嗕恭p=16閿涘畭isGoingBackwards=24`閿涘苯鍑＄紒蹇斿竴婢?闁棜顢戦敍灞炬弓鐎瑰本鍨氶妴?
- **Fusion 0.4 V8 / 0.6 PD閿涘牊妫悧鍫礆**閿涙矮绮?236 濞嗏€冲枀缁涙牕鎮楅崡鈩冾劥閿?29 濞?`isGoingBackwards`閿涘ap=0閵嗕恭p=4閵?
- **閸忔娊鏁崣鎴犲箛閿?* 娑撱倓閲滈弮銉ョ箶閻?`pd_reset` 閸戠姳绠В蹇旑劄闁垝璐熼惇鐕傜礄PD-only 1,893/1,894閿涘畺usion 235/236閿涘绱濋崶鐘辫礋鐎圭偤妾敮褔妫块梾鏃€妲?5閳? 鐢嗏偓灞肩瑝閺?4閿涙盯浜剧捄?PD 閻?D 妞ゅ綊鏆遍張鐔活潶濞撳懐鈹栭敍灞藉涧閸撯晠銈遍崪宀€娈?P 鏉堟挸鍤敍瀹島` 缂佸繐鐖?鍗?閵?
- **閻劍鍩涢崚銈嗘焽閹存劗鐝涢敍?* PD 鏉烆剙鎮滈柌蹇撱亰婢堆嶇幢60% V8 + 40% PD 濮ｆ柨甯弶銉ф畱 40/60 閸氬牏鎮婇妴?

**閺屻儱鍩岄惃鍕瀻閺€顖氬棘閺佸府绱?* `RoadFollowConfig` 姒涙顓?`lookahead_row=88, k_lat=.15, k_look=2, k_head=0, k_d=10, smoothing=.6, max_hold=4, deadband .08/.03, reversal .12, pulse 1, recovery .7, max_steer 5`閿涙稒鏆ｉ崷娲暕鐠?`road_race_controller.json` 鐟曞棛娲?`k_d=6, max_hold_decisions=40, recovery_u=.85`閿涘苯鍙炬担娆愰儴閻劑绮拋銈冣偓淇檙oad_time_trial_controller.json` 閺?Time Trial 閻ㄥ嫪绔撮崷鍫濆棘閺佸府绱濇稉宥囨暏娴?GP閵?

**閺冭泛绨梻顕€顣介敍?* 閸掑棙鏁幋鎰鐎圭偞婧€娴ｈ法鏁?`road_bridge` 闁夸焦顒為敍瀛睺EP 閹澘銈介崜宥堢箻 4 鐢嶇幢閹存垳婊戦惃?`v8_road_pd_drive.py` 閻劏鍤滈悽杈箥鐞涘瞼娈?common bridge閿涘苯鐤勫ù瀣？闂?5閳? 鐢嶇礉鐎佃壈鍤?`pd_reset` 濮ｅ繑顒炵憴锕€褰傞妴涓?妞ょ顫﹀〒鍛敄閵嗗倸鍘涚紓鈺佺毈 PD 婢х偟娉弰顖氭躬鐞涖儱浼╅幋鎴滄粦閼奉亜绻侀惃鍕鎼村繘妫舵０姗堢礉娑撳秵妲搁崚鍡樻暜閸欏倹鏆熼惃鍕６妫版ǜ鈧?

**娣囶喗顒滈敍?* `--pd-scale` 姒涙顓婚弨鐟版礀 **1.0**閿涙矤usion 閺夊啴鍣搁弨閫涜礋 `w_v8=0.6, w_pd=0.4`閿涙矖--pd-normalize-dt` 姒涙顓诲鈧崥顖ょ礉閹稿鐤勯梽鍛姎闂傛挳娈х紓鈺傛杹 `k_d`閿涘苯褰ч張澶愭？闂?閳? 閹?>8 閹靛秹鍣哥純顕嗙礉娴犮儴绻庢导濂告敚濮濄儴顢戞稉鎭掆偓?

#### 13.2 婢堆冮泦閸椻剝顒撮惃鍕斧閸ョ姳绗岄懡澶婃勾閹垹顦叉穱顔筋劀閿?026-12-13閿?

**婢跺秵绁寸紒鎾寸亯閿?*
- `v8_road_pd_pd_branchparams`閿?,176 濞嗏€冲枀缁涙牭绱?67 濞?`isGoingBackwards`閿涙稒娓堕崥?lap=2閵嗕恭p=0閿涘畭terrainType=4`閿涘D `held/lost_straight`閿涘矁婧呮潏鍡楁躬閹哄銇旈妴?
- `v8_road_pd_fusion_6040_branchparams`閿?90 濞嗏€冲枀缁涙牭绱?10 濞?`isGoingBackwards`閿涙稒娓堕崥?lap=2閵嗕恭p=8閿涘苯鎮撻弽宄版躬閼藉婀存稉?PD 閺傜懓鎮滅紙鏄忔祮閵?
- 娑撱倖顐兼＃鏍偧 `isGoingBackwards=24` 闁棄褰傞悽鐔锋躬 `terrainType=4` 闂勫嫯绻庨敍娑欘劃閸?PD `fresh` 娑撱垹銇戦敍宀冪箻閸?`held`閿涘畭u` 娴犲秳绻氶幐?/ 鐠哄啿鍩?鍗?.85閳?.0閵?

**閸樼喎娲滈敍?* 閸掑棙鏁?`RoadFollower.control()` 閸?`fresh` 閺冭泛顩ч弸?`state['terrainType']==4`閿涘奔绱伴悽銊ュ讲鐟欎浇鐭炬潏?娑擃厼绺剧粭锕€褰跨憴锕€褰傞幁銏狀槻閿涘潉recovery_u`閿涘鈧倹鍨滄禒顒傛畱閹貉冨煑閼存碍婀版稉鈧惄缈犵炊 `follower.update(rgb, {})`閿涘本濡告潻娆愭蒋閼藉婀撮幁銏狀槻閸忚櫕甯€娴滃棴绱辩紒鎾寸亯閸︺劎绮撻悙鐟版倵閻ㄥ嫬銇囧?閼藉婀存稉濠忕礉PD 婢惰精鐭鹃崥搴″涧閼虫垝绻氶幐浣规＋閺傜懓鎮滈幋鏍纯鐞涘矉绱漋8 fallback 閸欏牆鍑＄紒蹇旀降娑撳秴寮烽敍宀冩簠鏉堝棗姘ㄩ幒澶娿仈閵?

**娣囶喗顒滈敍?*
- `v8_road_pd_drive.py` 閺傛澘顤?`--pd-use-terrain`閿涘矂绮拋?**瀵偓閸?*閿涙稒甯堕崚璺虹杽妤犲本濡?`terrainType` 娴肩姷绮?`RoadFollower`閿涘奔绗岄崚鍡樻暜 `autodrive_road` 娑撯偓閼锋番鈧?
- `--pd-scale` 娣囨繃瀵?**1.0**閿涘畭road_race_controller.json` 閸欏倹鏆熸稉宥呭綁閿涙矤usion 娴?`w_v8=0.6, w_pd=0.4`閿涙矖--pd-normalize-dt` 娴犲秴绱戦崥顖樷偓?
- 閺冦儱绻旈弬鏉款杻 `pd_terrain`閵嗕梗pd_recovery`閵?

**PD-only 缂佹挻鐏夐敍鍫熷灇閸旂噦绱氶敍?* `v8_road_pd_pd_terrain`閿?36 濞嗏€冲枀缁涙牓鈧?2.80 缁夋帇鈧梗finished=true`閵嗕梗max_lap=3`閵嗕梗max_cp=28`閵? 濞嗭繝鈧棜顢戦敍?45 濞?PD recovery閵嗗倽顕╅弰搴″瀻閺€顖氬棘閺?+ terrainType 閹垹顦?+ 60/40 閸撳秶娈?PD-only 瀹歌尙绮￠懗钘夌暚閹存劒绗侀崷鍫涒偓?

#### 13.3 Fusion 閹垹顦查弮浣界熅婢惰精瑙﹂敍姘粻濮濄垼鐎洪崥鍫礉娣囨繄鏆€ PD-only閿?026-12-13閿?

**缁楊兛绨╁▎鈩冧划婢跺秵姊虹捄顖滅波閺嬫粣绱欓弴鏉戞▕閿涘绱?* `v8_road_pd_fusion_6040_recovery_held` 閸欘亣绐囨禍?362 濞嗏€冲枀缁涙牭绱?54 濞嗭繝鈧棜顢戦敍灞炬付閸?lap=0閵嗕恭p=16閿涘本婀€瑰本鍨氶妴淇檚ource_counts` 娑?`pd_recovery=279`閵嗕梗fusion=77`閵嗕梗v8_fallback=6`閵?

**娑撹桨绮堟稊鍫熸纯瀹割噯绱?* 閹垹顦查弮浣界熅閹跺﹦绮锋径褍顦块弫鐗堫劄闁棄鍨忛幋鎰啊 `pd_recovery`閿涘奔绲惧銈嗘闁捁鐭?PD 閻?`u` 閺堫剝闊╅崷?鍗?.85/鍗? 娑斿妫块弶銉ユ礀缂堜紮绱辩紒鏇＄箖 60/40 閸氬函绱濆▽鈩冩箒娴犺缍?V8 闂冭鍑归敍宀冩簠鏉堝棛娲块幒銉潶 PD 閻ㄥ嫭鎲滈崝銊ョ敨閻偓閹哄銇旈妴鍌涙付閸?10 濮?`pd_u` 娴?閳?.85 鐠哄啿鍩?+1.0 閸欏牆娲?閳?.0閿涘畭executed_label` 閸?Left/A/Right 娑斿妫块崣宥咁槻閵嗗倹浠径宥嗘⒑鐠侯垯绗夐弰顖溓旂€规艾娅掗敍灞藉冀閼板本鏂佹径褌绨?PD 閸︺劏宕忛崷?闁棜顢戦惃鍕盁閼铰扳偓?

**缂佹捁顔戦敍?*
- **V8+PD fusion 娑撳秵鍨氱粩?*閿涙碍顒滅敮姝岀熅濞堝灚鐥呴張澶嬫閺勭偓鏁归惄濠忕礉閹剧偛顣鹃崥搴濈瘍濞屸剝婀佺紒褎澹?V8 閻ㄥ嫬娲栧锝堝厴閸旀冻绱辨稉銈嗩偧閹垹顦查弮浣界熅闁棄銇戠拹銉礉缁楊兛绨╁▎鈩冩纯瀹割喓鈧?
- **PD-only + terrainType 閺勵垰缍嬮崜宥呮暜娑撯偓鐞氼偄鐤勯張楦跨槈閺勫氦鍏樼€瑰矁绂岄惃鍕煙濡?*閿涙瓪v8_road_pd_pd_terrain` 836 濞嗏€冲枀缁涙牓鈧?2.80 缁夋帇鈧椒绗侀崷鍫涒偓? 濞嗭繝鈧棜顢戦妴?
- 娑撳秴鍟€閸?fusion 娑撳﹦鎴风紒顓＄殶閺夊啴鍣?閺冧浇鐭鹃敍娑滅箹鐏炵偘绨拹鐔虹波閺嬫嚎鈧?

**娑撳绔村銉窗** 閼奉亜濮╂す楣冣敀閸╄櫣鍤庨弨鍦暏
```powershell
D:\Anaconda\python.exe .\v8_road_pd_drive.py --mode pd --pd-use-terrain ...
```
閼汇儴顩︾紒褏鐢荤捄顖滃殠 1 閻ㄥ嫯顕㈤棅瀹犵窡閸斺晪绱濇惔鏂句簰 PD-only 娴ｆ粈璐熼崣鍌濃偓鍐╁付閸掕埖绨敍灞惧灗閸楁洜瀚В鏃囩窛 V8-only閿涙稐绗夐崘宥勫▏閻?V8+PD fusion閵嗕繖fusion_recovery` 娣囨繄鏆€娑撳搫鐤勬灞界磻閸忕绱濇担鍡曠瑝娴ｆ粈璐熼幒銊ㄥ礃闁板秶鐤嗛妴?

#### 13.4 閹稿鏁ら幋閿嬫煙濡楀牊鏁兼稉?75% PD + 25% V8閿?026-12-13閿?

**瑜版挸澧犳禒锝囩垳姒涙顓婚敍鍫熸拱鏉烆喖鍑￠弨鐧哥礆閿?*
- `--mode fusion`閿涙瓪command = 0.25 * S_v8 + 0.75 * u_pd`閿涘矂妲囬崐?0.15閿?
- `--fusion-recovery` 姒涙顓婚崗鎶芥４閿涘牅绗夐崘宥堫唨 PD recovery 缂佹洝绻冮摶宥呮値閿涘绱?
- 閺傛澘顤?`--wrongway-v8`閿涘矂绮拋銈呭彠闂傤叏绱卞鈧崥顖氭倵 `isGoingBackwards != 0` 閺冨墎娲块幒銉ゅ▏閻?V8 mask閿涘矁顔€ V8 鐠愮喕鐭楅幘鐐差暰/闁棜顢戦崶鐐搭劀閿涘苯娲栭崚鐗堫劀鐢摜濮搁幀浣告倵閸愬秵浠径?75/25閵?

**閻炲棛鏁遍敍?* PD-only 瀹告彃鐤勯張鍝勭暚閹存劒绗侀崷鍫礄836 濞嗏€冲枀缁涙牓鈧?2.80 缁夋帇鈧? 濞嗭繝鈧棜顢戦敍澶涚礉閹碘偓娴?PD 鎼存柧璐熸稉浼欑幢V8 閸欘亙缍旀稉?25% 瀵邦喛鐨熼妴鍌欑閸?60/40 + PD recovery 閺冧浇鐭鹃弰顖氭躬 PD 瀹稿弶鎲滈崝銊︽鏉╂稐绔村銉︽杹婢?PD閿涘苯娲滃銈嗘纯瀹割喓鈧倻骞囬崷銊ュ帥濞村鍑?75/25閿涘苯鍟€濞村鈧?5/25 + V8 闁棜顢戠憰鍡欐磰閳ユ縿鈧?

**閸忓牊绁寸痪?75/25閿?*

```powershell
cd E:\exchange-epfl\Machine_Learning\Project2\SupervisedLearning

D:\Anaconda\python.exe .\v8_road_pd_drive.py `
  --mode fusion `
  --pd-use-terrain `
  --w-v8 0.25 --w-pd 0.75 --threshold 0.15 `
  --v8 .\checkpoints\bc_model_v8.pt `
  --state "E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\mgba_start.state" `
  --max-seconds 600 --max-decisions 4000 `
  --log-dir .\log\v8_road_pd_fusion_2575
```

閼汇儰绮涢崡鈥愁暰/闁棜顢戦敍灞藉晙濞?V8 閸ョ偞顒滅憰鍡欐磰閿?

```powershell
D:\Anaconda\python.exe .\v8_road_pd_drive.py `
  --mode fusion `
  --pd-use-terrain --wrongway-v8 `
  --w-v8 0.25 --w-pd 0.75 --threshold 0.15 `
  --v8 .\checkpoints\bc_model_v8.pt `
  --state "E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\mgba_start.state" `
  --max-seconds 600 --max-decisions 4000 `
  --log-dir .\log\v8_road_pd_fusion_2575_v8rec
```

瑜版挸澧?`v8_road_pd_drive.py` SHA256 `2431967d閳?d0890`閵嗗倸鍨界拠浼欑窗缁?75/25 閼汇儴鍏樻穱婵囧瘮 PD-only 閻ㄥ嫮菙鐎规碍鈧嶇礉娴兼ê鍘涙穱婵堟殌閿涙稖瀚㈤崣顏勬躬闁棜顢戦弮璺哄毉闂傤噣顣介敍瀹峷8_wrongway` 閻ㄥ嫭顒為弫鏉挎嫲閺冭埖婧€閸愬秴宕熼悪顒冪殶閿涘奔绗夌憰浣告倱閺冭埖鏁奸弶鍐櫢閵?

#### 13.5 缁?75/25 闁俺绻冮敍?026-12-13閿?

`v8_road_pd_fusion_2575` 鐎圭偞婧€缂佹挻鐏夐敍?

- **finished=true**閿?44 濞嗏€冲枀缁涙牓鈧?03.02 缁夋帇鈧梗max_lap=3`閵嗕梗max_cp=28`閿?
- `source_counts`閿涙瓪fusion=855`閵嗕梗v8_fallback=89`閿?
- `pd_reset_count=5`閿?
- 閸斻劋缍旈敍姝€eft 432 / Right 307 / A 205閿?
- `isGoingBackwards` 閸掑棗绔烽敍?=130閵?=748閵?6=34閵?4=32閿涙稓婀″锝夆偓鍡氼攽鐠囩粯鏆?66 濞嗏槄绱濇担鍡樻付缂佸牆鐣幋鎰瑏閸﹀牄鈧?

**缂佹捁顔戦敍?* `w_v8=0.25, w_pd=0.75`閵嗕梗fusion_recovery=false`閵嗕梗wrongway_v8=false` 閺勵垰缍嬮崜宥呭讲閻劎娈?V8+PD 閼奉亪鈹氶柊宥囩枂閵嗕繖--wrongway-v8` 濞屸剝婀佹担璺ㄦ暏閿涘矁顕╅弰搴ｅ嚱 75/25 瀹歌尪鍏樼€瑰本鍨氶敍娑滃殰閸斻劑鈹氭す璺虹唨缁惧じ绻氶悾娆掔箹娑擃亪鍘ょ純顕嗙礉娑撳秴鍟€鐠?fusion 閺冧浇鐭鹃妴?

**娑撳绔村銉窗** 閸ョ偛鍩屾禍铏硅閸︺劎骞?P1 閻戠喐绁撮敍鍫濆涧鐠囨眹鈧線娼ら棅鐐解偓涔?/PD 鐠佹澘缍嶉敍澶涚礉绾喛顓荤€圭偞妞傞柌鍥肠閸滃本瀵滈柨顔款嚢閸欐牭绱遍梾蹇撴倵鏉╂稑鍙?P2 鐠囶參鐓剁拫鍐ㄥ閸?P3 A/B/C閵?

#### 13.6 P1 娴滆櫣琚崷銊у箚閻戠喐绁寸紒鎾寸亯娑?PD 鐟曞棛娲婃穱顔筋劀閿?026-12-13閿?

`p1_shadow_60s`閿涘牅姹夌猾濠氣敋妞硅绱濋棃娆撶叾閿涘绱?

- 1,091 濞嗏€冲枀缁涙牓鈧?5.12 缁夋帇鈧?2.82 Hz閿涙矖capture_mismatches=0`閿涘本澧嶉張?RGB `(160,240,3)`閵嗕胶浼嗘惔?`(160,240)`閵嗕梗capture_frame_skew=0`閿?
- 閻溾晛顔嶉幐澶愭暛閸掑棗绔烽敍娆?691閵嗕俯eft=242閵嗕阜ight=92閵嗕阜elease=66閿?
- `v8_direction`閿涙traight 576閵嗕勾eft 273閵嗕菇ncertain 141閵嗕购ight 101閿?
- 闁捁鐭?PD `pd_fresh=1083/1091`閿涘奔绲?`pd_usable` 閸欘亝婀?**318/1091閿?9.1%閿?*閿涘畭pd_reset_count=464`閿?
- `speech_requests=374` 閸欘亝妲搁崐娆撯偓澶庮唶瑜版洩绱漙spoken_requests=0` 缁楋箑鎮庨棃娆撶叾妫板嫭婀￠妴?

**闂傤噣顣介敍?* P1 閸忋儱褰涙禒宥嗗瘻閳ユ粌鎶氶梻鎾韫囧懘銆忕粵澶夌艾 4閳ユ繈鍣哥純?PD閿涙稑鐤勯梽鍛存？闂呮梹妲?4/5/6/7閿?=626閵?=218閵?=204閵?=41閿涘绱濋幍鈧禒銉ㄧ箮娑撯偓閸楀﹥顒炴銈夊櫢缂冾喖顕遍弫甯礉`pd_streak` 瀵板牓姣﹂崚?2閿涘D `usable` 鐟曞棛娲婇崣顏呮箒 29%閵嗗倽绻栨稉宥嗘Ц PD 閹扮喓鐓℃稉銏犮亼閿涙矖pd_fresh` 鐎圭偤妾弰?99.3%閵?

**娣囶喗顒滈敍?* `in_game_audio_demo.py` 婢х偛濮?`--pd-normalize-dt`閿涘矂绮拋銈呯磻閸氼垽绱伴梻鎾 5閳? 鐢勬閹?`k_d` 閹?`4/frame_delta` 缂傗晜鏂侀敍灞借嫙缂佈呯敾缁鳖垵顓?streak閿涙稑褰ч張澶愭？闂?閳? 閹?>8 閹靛秹鍣哥純顔衡偓鍌涙）韫囨鏌婃晶?`pd_effective_kd`閵嗗倸缍嬮崜宥堝壖閺?SHA256 `2abe5005閳?2cb57`閵?

**婢跺秵绁撮柅姘崇箖閿?026-12-13閿涘绱?* `p1_shadow_60s_v2` 1,136 濞嗏€冲枀缁涙牓鈧?8.61 缁夋帇鈧?2.82 Hz閿涙矖capture_mismatches=0`閿涘GB/閻忔澘瀹宠ぐ銏㈠Ц閸?`capture_frame_skew=0` 閸忋劑鍎村锝呯埗閿涙矖pd_fresh=1,100`閵嗕梗pd_usable=1,097閿?6.6%閿涘ˇ閵嗕梗pd_reset_count=1`閿涙稓甯虹€硅埖瀵滈柨顔煎瀻鐢?A=731閵嗕俯eft=248閵嗕阜ight=88閵嗕阜elease=57閿涘牆褰熼張?12 閺夆€虫倱閺冭埖瀵?瀵倸鐖堕柨顕嗙礉瀹歌尪顔囪ぐ鏇礆閿涙盯娼ら棅?`spoken=0`閵嗕揪1 闁俺绻冮妴?

**PD 閺傜懓鎮滅憰鍡欐磰閿?* `pd_direction` left 565閵嗕购ight 444閵嗕够traight 88閵嗕菇ncertain 39閿涙矂8 `uncertain` 160閵嗕揪1 閸欘亪鐛欑拠浣筋唶瑜版洩绱濇稉宥堢槑娴犻攱褰佺粈杞扮喘閸旓絻鈧?

**娑撳绔村銉窗P2 鐠囶參鐓剁拫鍐ㄥ閵?* 鐟欏棜顫庣紒褏鐢荤痪?15 Hz閿涙稖顕㈤棅铏付韫?1 缁夋帒鎯庨崝銊ょ濞嗏槄绱濋幘顓熸杹閺堢喖妫挎稉宥呭綌闂?娑撳秵鍩呴弬顓ㄧ礉閸欘亙绻氶悾娆愭付閺傜増婀侀弫鍫濃偓娆撯偓澶涚幢鐠佹澘缍嶉崐娆撯偓澶嗗晪鐠ч攱鎸遍妴浣芥崳閹绢參妫块梾鏂挎嫲閻溾晛顔嶉幐澶愭暛閸欐ê瀵查敍灞藉晙閸?P3 A/B/C閵?

#### 13.7 P2 鐠囶參鐓剁拫鍐ㄥ瀹告彃鐤勯悳甯礄2026-12-13閿?

**鐎圭偟骞囬敍?* `in_game_audio_demo.py` 閺傛澘顤?`--scheduler {legacy,p2}`閿涘矂绮拋?`p2`閿涙矖AdviceScheduler` 閸嬫岸娼梼璇差敚鐠嬪啫瀹抽敍?
- 閻╂悂鍋︽稉銈嗩偧鐎圭偤妾挧閿嬫尡閼峰啿鐨?`--speech-min-interval 1.0` 缁夋帪绱?
- 閹绢厽鏂侀張鐔兼？娑撳秴褰旈棅鐐解偓浣风瑝閹搭亝鏌囬敍娑欐煀閸婃瑩鈧褰х憰鍡欐磰 pending閿涘奔绗夐幒鎺楁Е閿?
- 閸婃瑩鈧绗屾稉濠冾偧瀹稿弶鎸遍惄绋挎倱閸掓瑩娼ゆ姗堢幢閺冪姴鈧瑩鈧?闂堟瑩鐓?鏉╁洦婀℃稉宥埶夐幘顓ㄧ幢
- 娴ｈ法鏁ら惌顓＄槤 `Left / Right / Straight`閿涘矂绮拋?`--speech-actions turns`閿涘瞼娲块柆鎾冲讲闂€鎸庢埂鐎瑰娼ら敍?
- 鐟欏棜顫庡顏嗗箚娑撳秶鐡戝?TTS閿涙稖顔囪ぐ?`scheduler_reason`閵嗕梗audio_active`閵嗕礁鈧瑩鈧鈧浇鎹ｉ幘顓炴嫲缂佹挻娼弮鍫曟？閵?
- `SupervisedLearning/p2_checks.py` 鐟曞棛娲婇張鈧惌顓㈡？闂呮柣鈧攻usy 闂冭顢ｉ妴渚€鍣告径宥呪偓娆撯偓澶堚偓浣规￥閸婃瑩鈧鈧焦鎸遍弨鍙ヨ厬鐟欏棜顫庣紒褏鐢婚弴瀛樻煀閿涘苯鍙忛柈銊┾偓姘崇箖閵?
- `SupervisedLearning/p2_audio_stats.py` 缂佺喕顓搁幒銊ф倞 Hz閵嗕礁鎶氶梻鎾閵嗕赋D 鐟曞棛娲婇悳鍥モ偓浣芥崳閹绢參妫块梾鏂烩偓浣糕偓娆撯偓澶嗗晪鐠ч攱鎸卞鎯扮箿閵嗕公ollow rate閵嗕焦鎸遍弨鍙ヨ厬鐟欏棜顫庨弰顖氭儊缂佈呯敾閵?

瑜版挸澧?`in_game_audio_demo.py` SHA256 `18eb9762閳?3c32d`閵?

**P2 濞村鐦崨鎴掓姢閿涘湐 缂佸嫸绱癡8 娴滃娆㈢拠顓㈢叾閿涘奔绗夋笟婵囧祦閻溾晛顔嶉幐澶愭暛閹舵垵鍩楅敍澶涚窗**

```powershell
$PY    = "D:\Anaconda\python.exe"
$REPO  = "E:\exchange-epfl\Machine_Learning\Project2\external\audio-output-test"
$VOICE = "Microsoft Zira Desktop"
$STATE = "E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\mgba_start.state"
$OUT   = Join-Path $REPO "logs\in_game_audio\p2_v8_60s"
Set-Location $REPO
New-Item -ItemType Directory -Force -Path $OUT | Out-Null

& $PY in_game_audio_demo.py `
  --output-dir $OUT `
  --state $STATE `
  --advisor v8 `
  --shadow-pd `
  --player-feedback off `
  --scheduler p2 `
  --speech-actions turns `
  --duration 0 `
  --inference-hz 15 `
  --voice $VOICE `
  --rate 220
```

鐠烘垵鐣?60 缁夋帟绶崗?`end`閿涘瞼鍔ч崥搴窗

```powershell
& $PY "E:\exchange-epfl\Machine_Learning\Project2\SupervisedLearning\p2_audio_stats.py" `
  --events (Join-Path $OUT "events.jsonl") `
  --speech-events (Join-Path $OUT "speech_events.jsonl") `
  --output (Join-Path $OUT "p2_stats.json")
```

闁插秶鍋ｉ惇瀣剁窗`speech_intervals.min >= 1.0`閵嗕梗speech_outcomes` 閺?cancelled閵嗕梗vision_during_speech.active_hz` 閺勵垰鎯佹禒宥嗗复鏉?12閳?3 Hz閵嗕梗scheduler_reasons` 娑?`busy/cooldown` 閺勵垰鎯侀崥鍫㈡倞閵嗕揪2 闁俺绻冮崥搴″晙閸?C 缂佸嫸绱癭--advisor hybrid --player-feedback on`閵?

#### 13.8 P2 B 缂佹挻鐏夋稉?WAV 妫板嫮绱︾€?C 缂佸嫰鍘ょ純顕嗙礄2026-12-13閿?

**P2 B 鐎圭偞绁撮敍鍧刾2_v8_60s`閿涘绱?*
- 937 濞嗏€冲枀缁涙牓鈧?3.08 缁夋帇鈧?2.82 Hz閿?9 閺夆剝鎸遍幎銉礄Left 10閵嗕阜ight 9閿涘鈧?
- `speech_intervals`閿涙edian 2.63 缁夋帇鈧沟in 1.50 缁夋帇鈧焦妫?<1 缁夋帇鈧?
- `scheduler_reasons`閿涙瓪duplicate=511`閵嗕梗no_candidate=393`閵嗕梗busy=14`閵嗕梗spoken=19`閵?
- `candidate_to_speech` median 5.7 ms閵嗕赋95 19.6 ms閿涙俺鐨熸惔锕€娅掓稉宥嗘Ц瀵ゆ儼绻滈弶銉︾爱閵?
- 閹绢厽鏂侀弮鎯邦潒鐟?`active_hz=5.26`閿涘矂娼ら棅?`idle_hz=7.87`閿涙瓍owerShell TTS 娴犲秴婀幎銏ｇカ濠ф劑鈧?
- V8 閺傜懓鎮?straight 296閵嗕菇ncertain 97閿涙备D left 564閵嗕购ight 252閵嗕经 缂佸嫬褰ч崥?V8閿涘本澧嶆禒?PD 瀹歌尪鐦戦崚顐ゆ畱鏉烆剙鎮滃▽鈩冩箒閹绢厹鈧?

**鐠囧﹥鏌囬敍?*
- 1 缁夋帗妲?*閺堚偓鐏忓繗鎹ｉ幘顓㈡？闂?*閿涘奔绗夐弰顖氭祼鐎规俺濡幏宥忕幢閺?PowerShell 鐠囶參鐓堕張顒冮煩 1.4閳?.6 缁夋帪绱濇稉宥堝厴閸欑娀鐓堕敍宀勬？闂呮棁鍤滈悞?1.5閳?.6 缁夋帇鈧?
- 閳ユ粏顩︽潪顑跨啊娴ｅ棙鐥呯拠纾嬬樈閳ユ繀瀵岀憰浣规Ц B 缂佸嫬褰ф穱?V8閿涙保 缂佸嫬绻€妞よ崵鏁?`--advisor hybrid`閵?
- 閹绢厽鏂侀弮鑸靛腹閻炲棙甯€閸?5.26 Hz 閺勵垱鐦￠弶陇顕㈤棅鍐叉儙閸斻劋绔村▎?PowerShell 闁姵鍨氶惃鍕┾偓?

**瀹告彃鐤勯悳甯窗** `CachedWavSpeech` 妫板嫮绱︾€?Left/Right/Straight 閸?`output/tts_cache/*.wav`閿涘瞼鏁?`winsound` 瀵倹顒為幘顓熸杹閿涙稑鎯庨崝銊︽妫板嫮鏁撻幋鎰剁礉娑斿鎮楅幘顓熸杹娑撳秴鍟€閸氼垰濮?PowerShell閵?00 WPM 娑撳鐤勫ù?clip 閺冨爼鏆辩痪?Left 0.724 s閵嗕阜ight 0.644 s閵嗕讣traight 0.764 s閿涙硞cheduler 娴兼俺鍤滈崝銊ф暏閺堚偓闂€?clip 鐠佸墽鐤?busy 閺冨爼妫块妴鍌涙煀婢?`--speech-repeat-seconds`閿涘苯褰查柅澶愬櫢婢跺秴鎮撴稉鈧弬鐟版倻閿涘牓绮拋?0閿涘瓔 缂佸嫮鏁?1.2 缁夋帒濮炶箛顐ｆ尡閹躲儵顣堕悳鍥风礆閵嗗倸缍嬮崜宥堝壖閺?SHA256 `67c7e030閳?bb84e`閵?

**C 缂佸嫭绁寸拠鏇炴嚒娴犮倧绱檋ybrid + 閻溾晛顔嶉崣宥夘洯 + WAV 缂傛挸鐡ㄩ敍澶涚窗**

```powershell
$PY    = "D:\Anaconda\python.exe"
$REPO  = "E:\exchange-epfl\Machine_Learning\Project2\external\audio-output-test"
$VOICE = "Microsoft Zira Desktop"
$STATE = "E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\mgba_start.state"
$OUT   = Join-Path $REPO "logs\in_game_audio\p2_c_hybrid_60s"
Set-Location $REPO
New-Item -ItemType Directory -Force -Path $OUT | Out-Null

& $PY in_game_audio_demo.py `
  --output-dir $OUT `
  --state $STATE `
  --advisor hybrid `
  --shadow-pd `
  --player-feedback on `
  --scheduler p2 `
  --speech-actions all `
  --speech-min-interval 1.0 `
  --speech-repeat-seconds 1.2 `
  --duration 0 `
  --inference-hz 15 `
  --voice $VOICE `
  --rate 300
```

鐠?60 缁夋帒鎮?`end`閿涘瞼鏁ら崥灞肩 `p2_audio_stats.py` 缂佺喕顓搁妴鍌烆暕閺堢噦绱扮挧閿嬫尡闂傛挳娈х痪?1.0閳?.5 缁夋帇鈧焦鎸遍弨鐐閹恒劎鎮?Hz 閹恒儴绻庨棃娆撶叾閵嗕赋D 閻ㄥ嫬涔忛崣鍐测偓娆撯偓澶庡厴鏉╂稑鍙嗛幓鎰仛閿涙稖瀚㈤惄鎾壕鐠囶垱鎸?Straight 婢额亜顦块敍灞藉晙閹?`--speech-actions` 閺€鐟版礀 `turns`閵?

#### 13.9 C 缂佸嫮绮ㄩ弸婊€绗岄垾婊勭梾閺?Accelerate閳ユ繀鎱ㄦ径宥忕礄2026-12-13閿?

**C 缂佸嫬鐤勫ù?`p2_c_hybrid_60s`閿?*
- 1,108 閸愬磭鐡ラ妴?6.46 缁夋帇鈧?2.81 Hz閿?9 閺夆剝鎸遍幎銉礉閸忋劑鍎?completed閵?
- 鐠囶參鐓堕敍姝€eft 33閵嗕阜ight 26閵?*Accelerate 0**閵?
- 鐠ч攱鎸遍梻鎾 median 1.344 缁夋帇鈧沟in 1.008 缁夋帇鈧?1 缁?0閿涙矅AV 閺冨爼鏆?0.64閳?.72 缁夋帇鈧?
- 閹绢厽鏂侀弮鎯邦潒鐟?6.05 Hz閿涘矂娼ら棅?7.05 Hz閿涙稒鐦?B 缂?5.26 Hz 閺勫孩妯夐弨鐟版澖閵?
- `scheduler_reasons`閿涙瓪no_candidate=667`閵嗕梗duplicate=291`閵嗕梗busy=72`閵嗕梗spoken=59`閵嗕梗cooldown=19`閵?
- `follow_rate=25/59=0.424`閿涙备D usable 684/1108 (61.7%)閵?

**濞屸剝婀?Accelerate 閻ㄥ嫬甯崶鐙呯窗**
- 閺?hybrid 鐟欏嫬鍨幎?`v8_direction == "straight"` 閹?`pd_direction == "straight"` 娑撯偓瀵板鏁奸幋?`uncertain`閵?
- 娴滃娆㈢紒鐔活吀閿涙瓪selected_direction` 閸欘亝婀?uncertain 498閵嗕勾eft 361閵嗕购ight 249閿?*straight 0**閿涙硞cheduler 濮樻瓕绻欓幏澶哥瑝閸?mask 1閿涘本澧嶆禒銉ょ瑝閸欘垵鍏橀幘顓熷Г閵?
- 閸氬本妞?mask 1 閻ㄥ嫭鏋冮張顒€甯弶銉ュ建 `Straight`閿涘奔绗夐弰顖滄暏閹寸柉顩﹂惃?`Accelerate`閵?

**瀹歌弓鎱ㄦ径宥忕窗**
- 閹惰棄鍤?`hybrid_direction()`閿涙瓘8 閻╃顢戞稉?PD 娑撳秵妲稿楦挎祮閸?閳?`straight`閿涙备D 瀵缚娴嗛崥?閳?PD 閺傜懓鎮滈敍姹窪 閻╃顢戞稉?V8 瀹革箑褰?閳?娣囨繄鏆€ V8 鏉烆剙鎮滈敍娌?/PD 瀹革箑褰搁崘鑼崐 閳?`uncertain`閵?
- mask 1 閺傚洦婀伴弨閫涜礋 `Accelerate`閿涘AV 妫板嫮绱︾€涙ê顤冮崝?`Accelerate`閿?00 WPM 娑?0.824 缁夋帪绱氶妴?
- 閻?C 缂佸嫬宸婚崣韫皑娴犺泛娲栭弨鐐煀鐟欏嫬鍨敍?,108 濞嗏€冲枀缁涙牔鑵?**124 濞嗏€茬窗闁?straight/Accelerate**閿涙硞elected 閸欐ü璐?left 482閵嗕购ight 313閵嗕菇ncertain 189閵嗕够traight 124閵?
- `p2_checks.py` 婢х偛濮?hybrid 閺傜懓鎮滃ù瀣槸閿涘苯鍙忛柈銊┾偓姘崇箖閿涙稑缍嬮崜?`in_game_audio_demo.py` SHA256 `67c7e030閳?bb84e`閵?

**娑撳绔存潪?C 缂佸嫸绱?* 閻劌鎮撴稉鈧崨鎴掓姢闁插秷绐囬敍灞界紦鐠侇喛绶崙铏规窗瑜?`p2_c_hybrid_accel_60s`閿涙盯鍣搁悙鍦箙 `speech_texts` 閺勵垰鎯侀崙铏瑰箛 `Accelerate`閿涘奔浜掗崣濠備箯閸欒櫕褰佺粈鐑樻Ц閸氾缚绮涢崣濠冩閵?

#### 13.10 閺?C 缂佸嫬顦插ù瀣剁窗Accelerate 娴犲秴浜哥亸鎴礉缂佈呯敾娣囶喗顒滈敍?026-12-13閿?

**`p2_c_hybrid_accel_60s` 缂佹挻鐏夐敍?*
- 1,177 閸愬磭鐡ラ妴?1.83 缁夋帇鈧?2.82 Hz閿?7 閺夆剝鎸遍幎銉礉閸忋劑鍎?completed閵?
- 鐠囶參鐓堕敍姝€eft 36閵嗕阜ight 26閵?*Accelerate 15**閿涘牆鍑℃禒?0 閸欐ɑ鍨?15閿涘奔绲鹃崣顏勫窗 19%閿涘鈧?
- 鐠ч攱鎸遍梻鎾 median 1.094 缁夋帇鈧沟in 1.005 缁夋帇鈧?1 缁?0閵?
- 閹绢厽鏂侀弮鎯邦潒鐟?7.40 Hz閿涘矂娼ら棅?5.42 Hz閿涙矅AV 閸氬海顏锝呯埗閵?
- `selected_direction`閿涙eft 521閵嗕购ight 323閵嗕菇ncertain 199閵嗕够traight 134閵?
- `scheduler_reasons`閿涙瓪duplicate=435`閵嗕梗no_candidate=383`閵嗕梗busy=238`閵嗕梗spoken=77`閵嗕梗cooldown=44`閵?
- `follow_rate=25/62=0.403`閿涙备D usable 744/1,177 (63.2%)閵?

**娑撹桨绮堟稊?Accelerate 娴犲秴鐨敍?*
- 閺傛媽顫夐崚娆掝唨 PD 瀵缚娴嗛崥鎴ｎ洬閻╂牔绨?V8 閻╃顢戦敍?46 濞?V8 straight 娑擃叏绱濈痪?213 濞?PD 瀵缚娴嗛崥鎴礉閺堚偓缂佸牆褰ч張?134 濞嗭繝鈧?straight閵?
- 鏉╂瑦顔岄弮銉ョ箶闁插矉绱漋8 straight + PD 瀵缚娴嗛崥鎴炴閿涘瞼甯虹€硅泛鐤勯梽鍛З娴ｆ粍妲?straight 163 濞喡扳偓涔磂ft 17閵嗕购ight 19閵嗕购elease 14閿?*PD 瀵缚娴嗛崥鎴濐樋閺佺増妲哥拠顖涘Г**閿涘本濡搁張顒冾嚉 Accelerate 閻ㄥ嫮澧栧▓鍨暭閹存劒绨℃潪顒€鎮滈幓鎰仛閵?
- scheduler 閻?busy/cooldown/duplicate 閸欏牊灏呴幒澶夌闁劌鍨?straight 閹绘劗銇氶敍灞惧娴犮儱褰ч崜?15 濞?Accelerate閵?

**閸愬秵顐兼穱顔筋劀閿?*
- hybrid 閺€閫涜礋**娴兼ê鍘涙穱鈥叉崲 V8 閻?straight**閿涙瓘8 閻╃顢戦弮鍓佹纯閹恒儵鈧?`straight`閿涘奔绗夐崘宥堫潶 PD 瀵缚娴嗛崥鎴ｎ洬閻╂牭绱盤D 瀵缚娴嗛崥鎴濆涧閸?V8 娑?`uncertain` 閺冭埖甯寸粻掳鈧?
- 娣囨繄鏆€閿涙瓘8/PD 閸氬奔璐熷锕€褰告稉鏂挎倱閸?閳?鐠囥儲鏌熼崥鎴幢瀹革箑褰搁惄绋垮冀 閳?`uncertain`閿涙备D straight + V8 瀹革箑褰?閳?娣囨繄鏆€ V8 鏉烆剙鎮滈妴?
- 閸樺棗褰?C 閺冦儱绻旈崶鐐存杹閿涙elected 閸欐ü璐?left 389閵嗕够traight 347閵嗕购ight 242閵嗕菇ncertain 199閿涙稒瀵?scheduler 濡剝瀚欑痪?82 閺夆剝鎸遍幎銉礉閸忔湹鑵?**Accelerate 31**閵嗕俯eft 31閵嗕阜ight 20閵?
- `p2_checks.py` 閸忋劑鍎撮柅姘崇箖閿涙稑缍嬮崜?`in_game_audio_demo.py` SHA256 `0938804b閳ヮ泴92973`閵?

**娑撳绔存潪顕嗙窗** 娴犲秶鏁?C 閸涙垝鎶ら柌宥堢獓閿涘本鏌婇惄顔肩秿瀵ら缚顔?`p2_c_hybrid_accel2_60s`閿涙稖绻栧▎鈥崇安鐠囥儴鍏橀弰搴㈡▔閸氼剙鍩?Accel閿涘苯鎮撻弮?PD 娴犲秴褰ч崷?V8 娑撳秶鈥樼€规碍妞傜悰銉ㄦ祮閸氭垯鈧?

#### 13.11 C 缂佸嫮顑囨稉澶庣枂閿涙艾澧犳潻娑滅箖婢舵哎鈧礁褰告潪顒冾嚖閹躲儰鎱ㄥ锝忕礄2026-12-13閿?

**`p2_c_hybrid_accel2_60s` 缂佹挻鐏夐敍?*
- 1,486 閸愬磭鐡ラ妴?16.02 缁夋帇鈧?2.81 Hz閿?4 閺夆剝鎸遍幎銉礉閸忋劑鍎?completed閵?
- 鐠囶參鐓堕敍娆癱celerate 33閵嗕俯eft 34閵嗕阜ight 27閵?
- 鐠ч攱鎸遍梻鎾 median 1.178 缁夋帇鈧沟in 1.005 缁夋帇鈧?1 缁?0閵?
- `follow_rate=37/61=0.607`閿涙备D usable 1,022/1,486 (68.8%)閵?
- `selected_direction`閿涙eft 537閵嗕购ight 399閵嗕够traight 369閵嗕菇ncertain 181閵?

**閻劍鍩涢崣宥夘洯閿?*
- Accelerate 娴犲秶鍔ф径顏勵樋閵?
- 閺堝妞傞張顒佹降鐠囥儱涔忔潪顒婄礉閸楀瓨濮ゆ禍?Right閵?

**閺冦儱绻旈崢鐔锋礈閿?*
- 33 濞?Accelerate 娑擃叏绱?0 濞嗭紕甯虹€硅泛鍑＄紒蹇斿瘻閻偓 A閿?0 濞嗭紕甯虹€硅埖顒滈崷銊ヤ箯鏉烆剨绱? 濞嗏剝顒滈崷銊ュ礁鏉烆剨绱濋崣顏呮箒 5 濞嗭紕甯虹€硅泛顦╂禍?release閿涙稑鍑＄紒蹇撴躬閸撳秷绻橀幋鏍祮瀵垱妞傞崘宥嗗Г Accelerate 瀵板牆鎯栨稉鏂款啇閺勬捁顕ょ€电鈧?
- Right 閹绢厽濮?27 濞嗏€茶厬閿?4 濞嗭紕甯虹€硅泛缍嬮弮璺烘躬閹?A閿? 濞嗭紕甯虹€硅泛鍑＄紒蹇撴躬瀹革箒娴嗛敍娑欐箒 1 濞?Right 閸?1 缁夋帞甯虹€硅泛鐤勯梽鍛箯鏉烆兙鈧?
- V8 uncertain + PD 瀵搫褰告潪顒佹閿涘8 閻?top class 閸忚泛鐤勯弰?A閿涙备D 鐟曞棛娲婇柅鐘冲灇娴滃棌鈧粍婀扮拠銉ヤ箯鏉烆剙宓堥幎銉ュ礁鏉烆兘鈧繄娈戝鍫滅伐娑斿绔撮妴?

**閺堫剝鐤嗘穱顔筋劀閿?*
- `player_feedback=on` 閺冭绱漙straight` 閸婃瑩鈧婀悳鈺侇啀瀹稿弶瀵?A 閹存牗顒滈崷銊ヤ箯閸欏疇娴嗛弮鍫曟饯姒涙﹫绱濇稉宥呭晙闁插秴顦查幎?Accelerate閵?
- 閻溾晛顔嶅锝呮躬瀹?閸欏疇娴嗛弮璁圭礉娑撳秴鍟€閹绢厽濮ら惄绋垮冀閺傜懓鎮滈敍宀勪缉閸忓秮鈧粍鍨滈崷銊ヤ箯鏉烆剙鐣犻崡瀛樺Г閸欏疇娴嗛垾婵勨偓?
- `hybrid_direction()` 婢х偛濮?V8 top class閿涙瓘8 uncertain 娑?top 閺?straight 閺冭绱濇稉宥堫唨 PD 瀵缚娴嗛崥鎴ｎ洬閻╂牭绱眛op 娑?PD 閻╃寮介弮璺哄灲閸愯尙鐛婇妴?
- 閸樺棗褰堕弮銉ョ箶閸ョ偞鏂侀敍姘卞 82 閺夆剝鎸遍幎銉礉**Accelerate 5**閵嗕俯eft 42閵嗕阜ight 35閿涙睔ccelerate 閸欘亜婀悳鈺侇啀閺夋儳绱?A 閺冭泛鍤悳鑸偓?
- `p2_checks.py` 閸忋劑鍎撮柅姘崇箖閿涙稑缍嬮崜?`in_game_audio_demo.py` SHA256 `e19991cb閳?fe3b`閵?

**娑撳绔存潪顕嗙窗** 閺傛壆娲拌ぐ鏇犳暏 `p2_c_hybrid_accel3_60s`閵嗗倽绻栧▎锟犲櫢閻愬湱鈥樼拋?Accelerate 閺勫孩妯夐崙蹇撶毌閵嗕礁涔忔潪顒佹娑撳秴鍟€閹躲儱褰告潪顒婄幢閼汇儴顫庡?Accel 婢额亜鐨敍灞藉讲閸愬秴宕熼悪顒佹杹鐎硅В鈧粌鍑￠幐?A 閺冨爼娼ゆ妯封偓婵婄箹娑撯偓閺壜扳偓?

#### 13.12 閸ョ偞绮撮悳鈺侇啀閹稿鏁幎鎴濆煑閿?026-12-13閿?

- 閻劍鍩涢幐鍥у毉 13.11 閻ㄥ嫪琚遍弶鈥叉叏濮濓絼绗夐幋鎰彌閿涙碍绁寸拠鏇♀偓鍛Ц鐟欏棗濮忓锝呯埗閻溾晛顔嶉敍灞惧瘻闁款喖寮介弰鐘垫畱閺勵垯绮惇瀣煂鐠ф盯浜鹃崥搴ｆ畱閹垮秳缍旈敍娑氭锤娴滆櫣鏁ら幋椋庢箙娑撳秴鍩岀挧娑壕閿涘奔绗夐懗鐣屾暏閻溾晛顔嶇€圭偤妾幐澶愭暛閸樼粯濮傞崚鎯邦嚔闂婄偨鈧?
- 瀹告彃娲栧姘剧窗
  - 娑撳秴鍟€閸ョ姳璐熼悳鈺侇啀瀹稿弶瀵?A 閹存牗顒滈崷銊ㄦ祮瀵垵鈧矂娼ゆ?Accelerate閿?
  - 娑撳秴鍟€閸ョ姳璐熼悳鈺侇啀濮濓絽婀?閸欏疇娴嗛懓宀勬饯姒涙娴夐崣宥嗘煙閸氭垶褰佺粈鎭掆偓?
- 娣囨繄鏆€閸樼喐婀?`player_feedback=on` 鐞涘奔璐熼敍姘卞负鐎硅泛鍑￠崥灞芥倻鏉烆剙闆嗛弮鍫曟饯姒涙ê鎮撴稉鈧幓鎰仛閿涙矖player_missing` 闂堟瑩绮妴?
- 娣囨繄鏆€ `hybrid_direction()` 閻?V8 top class 娣囨繃濮㈤敍姝? uncertain 娑?top 閺?straight 閺冩湹绗夌拋?PD 瀵缚娴嗛崥鎴ｎ洬閻╂牭绱眛op 娑?PD 閻╃寮介弮璺哄灲閸愯尙鐛婇妴?
- 瑜版挸澧?`in_game_audio_demo.py` SHA256 `7c0c6082閳?a0893`閿涙矖p2_checks.py` 闁俺绻冮妴?

#### 13.13 璁粌 normal/recover 鐘舵€佸ご锛?026-12-13锛?
**鏁版嵁锛?*
- 鐩存帴鐢?V8 鐨?`demonstrations/run_*.npz` 鍜?`recovery_*.npz`锛涘叡 19 涓?run銆?0,411 甯с€?- 鐘舵€佸ご杈撳叆鍙敤 `frames`锛屽苟鍙栧綋鍓嶅抚 + 涓婁竴甯х殑鍐荤粨 V8 鐗瑰緛锛?072脳2锛夛紱telemetry 鍙敤鏉ユ墦鏍囩锛屼笉杩涘叆妯″瀷銆?- 鏍囩鍏堟寜 run 瀹氫箟锛歚run_*.npz=normal`锛宍recovery_*.npz=recover`銆?- train锛歳un_01鈥?8 + recovery_01鈥?5锛泇al锛歳un_09/10 + recovery_06锛泃est锛歳un_11/12 + recovery_07銆傛寜 run 鍒囧垎锛屾棤鐩搁偦甯ф硠婕忋€?
**妯″瀷/璁粌锛?*
- `SupervisedLearning/src/state_head.py`锛歀ayerNorm + 256 闅愬眰 MLP锛屼簩鍒嗙被銆?- `SupervisedLearning/state_train.py`锛氬喕缁?V8 backbone锛屾彁鍙栧綋鍓?涓婁竴甯х壒寰侊紝AdamW + 绫诲埆鏉冮噸锛屾寜 val AP 鏃╁仠銆?- 璁粌鏍锋湰 6,992锛坮ecover 393锛宯ormal 6,599锛夛紝best epoch 20锛岄槇鍊煎湪 val 涓婇€?0.10銆?
**娴嬭瘯缁撴灉锛坮ecovery_07 + run_11/12锛夛細**
- AUROC 0.9942锛孉P 0.8822銆?- 闃堝€?0.10锛歳ecall 0.9437锛?7/71锛夈€乸recision 0.67銆丗PR 0.0203锛?3/1,622锛夈€?- val锛欰UROC 0.9722銆丄P 0.8002銆乺ecall 0.7031銆丗PR 0.0048銆?- `state_checks.py` 閫氳繃锛歳ecovery_07 鍓?16 甯у叏閮ㄨ秴闃堝€硷紝run_11 涓?0 甯с€?
**浜х墿锛?*
- checkpoint锛歚SupervisedLearning/checkpoints/state_head_v1.pt`锛孲HA256 `f33b289d鈥96873`銆?- 鎸囨爣锛歚SupervisedLearning/log/state_head_v1.json`銆?- 娉ㄦ剰锛氬綋鍓?recover 鏍囩鏄?run 绾у埆锛宺ecovery run 涓珮閫熷抚涔熺畻 recover锛涗笅涓€姝ュ彲鍐嶇敤 `speed/cp/lap/terrain/isGoingBackwards` 鍋氱獥鍙ｆ爣绛撅紝鍖哄垎鈥滄挒澧?鍗′綇/宸叉仮澶嶁€濄€傜姸鎬佹満闆嗘垚鏃朵粛闇€婊炲洖鍜屾渶鐭寔缁椂闂淬€?

#### 13.14 状态头 v2 与闭环状态机接入（2026-12-13）

**v1 的问题：** v1 用 run 级别标签（整段 recovery run=recover），测试指标很好，但把 normal run 里的低速/撞墙帧也判成 normal；回放 normal run 时 recover 触发过多，属于标签太粗。

**v2 标签：** 不再按 run 一刀切，而是从 telemetry 生成帧标签：
- 所有 run 中 `speed <= 250` 的帧为 recover；
- 前后各扩 4 帧；
- normal run 的前 1 秒不计入 recover，避免起跑静止被当作撞墙。
- 训练 6,992 帧，recover 359、normal 6,633。

**v2 测试指标（帧级）：** AUROC 0.743、AP 0.362；阈值 0.42 时 recall 0.430、FPR 0.042。指标下降是预期的，因为 v1 的 run 级高分主要来自“整段 recovery run”，不是真正的卡住状态。v2 更适合闭环，但仍需要实机验证。

**状态机已接入 `v8_road_pd_drive.py`：**
- `--state-head checkpoints/state_head_v2.pt` 启用；
- 当前/上一帧冻结 V8 特征 → 状态头 → `p_recover`；
- 连续 3 帧 `p_recover >= 0.8` 才进入 recover（默认阈值用 0.8，而不是 checkpoint 的 0.42，避免误触发）；
- recover 直接使用 V8 mask，正常状态仍为 `w_v8=0.25 / w_pd=0.75`；
- 最短 recover 0.5 秒，退出需要 `p_recover < 0.05` 持续 0.5 秒；
- 前 2 秒不允许进入 recover，避免起跑静止误触发；
- 日志新增 `recover_prob/state_active/state_transition/state_enter_count`。

**离线回放（v2 + 0.8 阈值 + 2 秒 grace）：**
- normal run 的 recover active fraction 约 0–8.9%，多数为 0–5%；
- recovery run 的 active fraction 约 45–90%；
- 说明状态机能抓到大部分 recovery 段，但 normal 仍有少量误触发，需要实机看是否影响圈速。

**当前哈希：**
- `v8_road_pd_drive.py` SHA256 `9e0cfd88…16f1e9`
- `state_head_v2.pt` SHA256 `07c80d85…e05c1`

**下一步：** 用户实机跑 `v8_state_recover_2575`，对比 `v8_road_pd_fusion_2575` 的圈速、碰撞和 recovery 次数；若 normal 误触发明显，再调高 enter threshold 或增加 enter frames。
