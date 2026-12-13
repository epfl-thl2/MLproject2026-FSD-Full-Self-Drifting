# 24-11-26
1. 鍘熷瓙鎿嶄綔瀹屾垚娴嬭瘯

# 25-11-26

## 浠婃棩缂栧啓鐨勪唬鐮?

1. 淇 `ReinforceLearning/src/automatic.py` 鐨勮禌杞﹀姩浣滐細
   - 宸﹁浆銆佸彸杞仮澶嶄负鈥滃姞閫?+ 鏂瑰悜閿€濄€?
   - 宸︽紓绉汇€佸彸婕傜Щ鎭㈠涓衡€滃姞閫?+ R + 鏂瑰悜閿€濄€?
   - 鍊掕溅鎭㈠涓衡€滀笅 + 鍒硅溅鈥濄€?
   - 璺炽€侀亾鍏枫€佸枃鍙€佹殏鍋滄仮澶嶄负鎸夋寚瀹氭椂闀挎寜浣忋€?
   - `confirm()` 鎸夐粯璁ら敭浣嶄繚鐣?Enter锛圙BA Start锛夈€?
   - 鏂板鍏紑鐨?`focus_mgba()`锛屼緵鍔犺浇鐘舵€佸墠灏嗘ā鎷熷櫒鍒囧洖鍓嶅彴銆?

2. 鏇存柊 `ReinforceLearning/src/test2.py`锛?
   - 缁堢杈撳嚭鍚屾鍐欏叆 `ReinforceLearning/log/telemetry_鏃堕棿鎴?log`銆?
   - 姣忔鍚姩鏂板缓鐙珛鏃ュ織鏂囦欢锛屽苟鎵撳嵃鏈鏃ュ織璺緞銆?
   - 浜哄伐閬ユ祴鏍″噯鐨勯粯璁よ鍙栭棿闅旀敼涓?2 绉掞紝鍗?0.5 Hz銆?

3. 鏇存柊 `ReinforceLearning/src/config.py`锛?
   - 澧炲姞鏃ュ織鐩綍銆乧heckpoint 鐩綍鍜?mGBA 璧峰鐘舵€佽矾寰勩€?
   - 澧炲姞鐢婚潰瑙傛祴鍙傛暟锛歚FRAME_SIZE = (100, 100)`銆乣FRAME_SKIP = 4`銆?
   - 澧炲姞 mGBA 娓告垙绐楀彛鏍囬鍖归厤鏉′欢銆?

4. 鎵╁睍 `ReinforceLearning/src/state_reader.lua` 鍜?`observation.py` 鐨勯€氫俊鍗忚锛?
   - `READ`锛氳鍙栧畬鏁撮仴娴嬪揩鐓с€?
   - `PING`锛氭鏌?Lua 妗ユ槸鍚︿粛鑳藉鐞嗗懡浠ゃ€?
   - `SAVE`锛氬皢褰撳墠 mGBA 鐘舵€佷繚瀛樺埌 `checkpoints/mgba_start.state`銆?
   - `LOAD`锛氶噸鏂板姞杞借鐘舵€侊紝鐢ㄤ簬鍚庣画蹇€?reset銆?
   - 澧炲姞 `MKSC_ACK` 鍜?`MKSC_ERR` 鍝嶅簲鏍煎紡銆?
   - `ObservationReader` 鏂板 `ping()`銆乣save_state()`銆乣load_state()`銆?

5. 鍦?`observation.py` 涓鍔犵敾闈㈤噰闆嗕笌棰勫鐞嗭細
   - `ScreenCapture`锛氶€氳繃 Windows GDI 鎴彇 mGBA 瀹㈡埛鍖猴紝浼樺厛灏濊瘯 `PrintWindow`锛屽け璐ユ椂鍥為€€鍒板睆骞?DC銆?
   - 鑷姩瑁佹帀榛戣竟骞朵繚鎸?GBA 鐨?3:2 鐢婚潰姣斾緥銆?
   - `rgb_to_gray()`銆乣resize_nearest()`銆乣max_frames()`銆?
   - `save_bmp()`锛氫笉渚濊禆 OpenCV/Pillow锛岀洿鎺ヤ繚瀛?BMP 渚涗汉宸ユ鏌ャ€?

6. 鏂板 `ReinforceLearning/src/bridge_test.py`锛?
   - 鐢ㄤ簬楠岃瘉 PING銆侀仴娴嬭鍙栥€佺姸鎬佷繚瀛樸€佺敾闈㈡姄鍙栧拰鐘舵€佸姞杞姐€?
   - 榛樿鎶撳浘鍒?`ReinforceLearning/log/capture_test.bmp`銆?

## 浠婃棩杩涜鐨勬祴璇?

1. 瀹屾垚 `automatic.py` 鍔ㄤ綔缁勫悎淇锛沗test.py` 鐨勮嚜鍔ㄦ寜閿鏍稿皻鏈噸鏂版墽琛屻€?

2. 浣跨敤 `test2.py` 澶氳疆璁板綍閬ユ祴骞跺鐓ф父鎴忕敾闈細
   - 瑙傚療鏃ュ織璁板綍鍒板姞閫熴€佸乏鍙宠浆銆佹紓绉昏緭鍏ャ€佹挒澧?闅滅鐗┿€佽崏鍦板拰澶氫汉姣旇禌纰版挒銆?
   - 0.5 Hz 閲囨牱涓嬭兘澶熶粠 `keys` 浣嶆帺鐮佽瘑鍒?A銆丄+宸︺€丄+鍙炽€丄+R銆丄+R+宸︺€?
   - 閫氳繃 `speed`銆乣cp`銆乣lap`銆乣hit`銆乣terrainType`銆乣place`銆乣race_state` 绛夊瓧娈甸獙璇佺姸鎬佸彉鍖栥€?

3. 鏌ラ槄鍘熷 Gym Retro 闆嗘垚銆佷綔鑰呰鏂囧拰娓告垙鏁版嵁绫诲瀷璇存槑锛岀‘璁ゅ瓧娈靛惈涔夛細
   - `place` 涓?0鈥?锛? 琛ㄧず绗竴鍚嶏紝7 琛ㄧず绗叓鍚?鏈€鍚庝竴鍚嶃€?
   - `cp` 浠?0 寮€濮嬶紝姣忎釜 checkpoint 澧炲姞 4锛屾渶澶у€奸殢璧涢亾鍙樺寲銆?
   - `isGoingBackwards` 涓?16 鎴?24 鏃惰〃绀烘柟鍚戦敊璇紝0 鎴?8 琛ㄧず姝ｅ父銆?
   - `race_state`锛?13 涓哄浜烘瘮璧涖€?15 涓?Time Trial銆?17 涓?Time Trial 缁撴潫銆? 涓哄浜烘瘮璧涚粨鏉熸垨闈炴瘮璧涚姸鎬併€?1 涓虹帺瀹舵渶鍚庝笖鍏朵粬瀵规墜鍧囧凡瀹岃禌銆?
   - `terrainType` 蹇呴』缁撳悎 `courseType` 鍒ゆ柇锛? 琛ㄧず璺宠穬銆佸埞杞︽垨婕傜Щ鍔ㄤ綔锛屼笉鏄櫘閫氬湴闈€?

4. 瀹屾垚浠ヤ笅鑷姩妫€鏌ワ細
   - `py_compile` 缂栬瘧 `observation.py`銆乣config.py`銆乣automatic.py`銆乣test2.py`銆乣enviroment.py`銆乣reward.py`銆?
   - `python test2.py --prepare-only` 鍙甯搁噸鏂扮敓鎴?`state_reader.lua`銆?
   - 浣跨敤妯℃嫙 TCP 瀵圭娴嬭瘯 `PING / SAVE / LOAD / READ`锛岃姹傜紪鍙枫€丄CK 鍜岄敊璇搷搴旇В鏋愭甯搞€?
   - 浣跨敤鍚堟垚鍥惧儚娴嬭瘯鐏板害杞崲銆?00脳100 缂╂斁銆佷袱甯?max 鍜?BMP 鍐欏浘銆?
   - `ScreenCapture` 鑳芥灇涓?mGBA 绐楀彛骞惰蛋閫氭埅鍥句唬鐮佽矾寰勶紱褰撳墠鑷姩娴嬭瘯鐜鏄潪浜や簰妗岄潰锛屾姄鍒扮殑鏄┖鐧界敾闈紝鐪熷疄娓告垙鐢婚潰浠嶉渶鍦ㄧ敤鎴锋闈㈤獙璇併€?

## 浠婃棩瀹屾垚鐨勫唴瀹?

1. 浜哄伐閬ユ祴瑙傛祴閾捐矾宸茬粡楠岃瘉鍙敤锛岀幇鏈?RAM 瀛楁瓒充互鏀寔 reward銆乨one 鍜岃皟璇曘€?
2. mGBA 鈫?Python 閫氫俊浠庘€滃彧璇婚仴娴嬧€濇墿灞曚负鈥滈仴娴?+ 鐘舵€佷繚瀛?鍔犺浇鈥濄€?
3. 宸插叿澶?100脳100 鐏板害鐢婚潰閲囬泦鍜岄澶勭悊鐨勪唬鐮佸熀纭€銆?
4. 纭鍚庣画 DQN 閲囩敤鐢婚潰杈撳叆锛岄仴娴嬪彧鐢ㄤ簬 reward銆乨one 鍜屾棩蹇椼€?

## 灏氭湭瀹屾垚

1. 灏氭湭鍦ㄧ湡瀹炰氦浜掓闈㈠畬鎴?`bridge_test.py` 鐨?SAVE銆丩OAD 鍜?BMP 鐢婚潰楠岃瘉銆?
2. 灏氭湭瀹為檯鐢熸垚鏈夋晥鐨?`checkpoints/mgba_start.state`銆?
3. 灏氭湭鎶婄敾闈㈣娴嬨€乺eward 鍜?done 鎺ヨ繘 `environment.step`銆?
4. 灏氭湭寮€濮嬬紪鍐?DQN 鐨?`agent.py`銆乣train.py` 鍜?`evaluate.py`銆?

## 涓嬩竴姝?

1. 鍦?mGBA 涓妸鍗′竵杞︽斁鍦ㄨ缁冭捣鐐癸紝杩愯 `bridge_test.py`銆?
2. 妫€鏌?`capture_test.bmp` 鏄惁涓虹湡瀹炴父鎴忕敾闈紝纭 state 淇濆瓨鍜屽姞杞芥垚鍔熴€?
3. preflight 閫氳繃鍚庯紝淇敼 `enviroment.py`锛屽疄鐜板畬鏁寸殑 `reset/step` 鎺ュ彛銆?

# 26-11-26

## mGBA 鐘舵€佸拰鐢婚潰 preflight

1. 瀹為檯杩愯 `bridge_test.py`锛岄獙璇?mGBA 鈫?Python 鍛戒护閾捐矾锛?
   - `PING` 鎴愬姛銆?
   - `SAVE` 鎴愬姛锛岀敓鎴?`checkpoints/mgba_start.state`銆?
   - `LOAD` 鎴愬姛锛屽姞杞藉悗 `frame` 鍜?`time` 閮戒粠淇濆瓨鐐圭户缁彉鍖栥€?
   - `generation` 濮嬬粓涓?0锛屽洜涓?`loadStateFile()` 涓嶈Е鍙?reset callback锛涘悗缁?reset 蹇呴』鏄惧紡璋冪敤 `reward.reset()`锛屼笉鑳戒緷璧?generation銆?

2. 绗竴娆′繚瀛樻椂杞﹁繕娌℃湁瓒婅繃璧疯窇绾匡細
   - HUD 鏄剧ず `Lap 1/3`锛屼絾鍐呭瓨 `lap=2005`銆?
   - 璇存槑 `lap` 鍦ㄨ秺杩囪捣璺戠嚎鍓嶅皻鏈垵濮嬪寲銆?
   - 杩欎釜 state 涓嶈兘浣滀负璁粌璧风偣銆?

3. 瓒婅繃璧疯窇绾垮悗閲嶆柊淇濆瓨锛?
   - `lap=0`銆乣cp=0`銆乣race_state=113`銆乣place=7`銆?
   - state 澶у皬涓?`78322` 瀛楄妭锛孲AVE/LOAD 鍧囨甯搞€?
   - 杩欒瘉鏄?`lap=0` 鎵嶈〃绀虹涓€鍦堟鍦ㄨ繘琛屻€?

4. 纭 Windows GDI 鎴彇 mGBA 瀹㈡埛鍖烘椂鍙緱鍒板乏涓婅灞€閮ㄧ敾闈€?
   - 鏀圭敤 mGBA 鍘熺敓 `emu:screenshot()`锛屾埅鍥惧昂瀵镐负 `240脳160`銆?
   - 鍘熺敓鐢婚潰鍐嶇缉鏀惧埌 `100脳100`锛屽畬鏁?HUD銆佽禌閬撳拰灏忓湴鍥鹃兘鑳戒繚鐣欍€?

## 鏈疆鏂板鍜屼慨鏀圭殑浠ｇ爜

1. `state_reader.lua` / `observation.py`锛?
   - 鏂板 `SHOT` 鍛戒护锛岃皟鐢?`emu:screenshot()`銆?
   - `ObservationReader` 鏂板 `read_screenshot()`銆乣capture_rgb()`銆乣capture_gray()`銆?
   - 淇濈暀 GDI `ScreenCapture` 浣滀负鍚庣画鍙兘鐨勫揩閫熸埅鍥炬柟妗堬紝浣嗚缁冮粯璁や娇鐢ㄥ師鐢熸埅鍥句繚璇佹纭€с€?
   - 璁剧疆鎴浘涓存椂璺緞 `ReinforceLearning/tmp/mgba_frame.png`銆?

2. `bridge_test.py`锛?
   - 鏂板鏈夋晥鐨?active 璧疯窇鐘舵€佹鏌ワ細`lap=0, cp=0, race_state=113/115`銆?
   - 鏂板 `--prestart` 妯″紡锛岀敤浜庡€掕鏃朵寒鐏墠淇濆瓨鍏钩璧疯窇鐘舵€併€?
   - prestart 鍒ゅ畾浣跨敤 `race_state=117, speed<100, time<500`銆?
   - 淇濆瓨鍓嶅彲绛夊緟鏈€澶?`--wait-start` 绉掞紱涓嶆弧瓒虫潯浠舵椂榛樿鎷掔粷瑕嗙洊 state銆?

3. `config.py`锛?
   - `ACTION_FRAMES` 浠?12 鏀逛负 4锛屽姩浣滃喅绛栭鐜囩害 15 Hz銆?
   - `MODE` 鏀逛负 `Race`銆?
   - `FINISH_RACE_STATES=(117,4)`锛宍ABORT_RACE_STATES=()`銆?
   - 娉ㄩ噴鏄庣‘ `lap` 鍜?`place` 閮芥槸 0-based銆?
   - 娉ㄩ噴鏄庣‘ `terrainType=7` 鍙兘琛ㄧず璺宠穬銆佸埞杞︽垨婕傜Щ銆?

4. `observation.py`锛?
   - `race_progress()` 鏀逛负 `lap * checkpoint_span + cp`銆?
   - 鏀寔 `lap=0/1/2/3`锛屼笉鍐嶉敊璇湴瑕佹眰 `lap>=1`銆?

5. `reward.py`锛?
   - `best_lap` 鍒濆鍊兼敼涓?0銆?
   - `lap_reward()` 鏀寔 0-based 鍦堟暟銆?
   - 瀹岃禌鏃朵細璁″叆鏈€鍚庝竴娆¤繃绾跨殑 lap reward锛屽啀鍙犲姞 finish reward銆?

6. `enviroment.py`锛?
   - 鏂板 `connect()`锛氬惎鍔ㄧ洃鍚€佺敓鎴?Lua 鑴氭湰骞剁瓑寰?mGBA 杩炴帴銆?
   - `reset()` 鏀逛负鍔犺浇 `mgba_start.state`锛岀瓑寰呮湁鏁堟瘮璧涚姸鎬侊紝鎶撳彇涓ゅ抚骞惰繑鍥?`100脳100` 鐏板害瑙傛祴銆?
   - `step(action_index)` 鎵ц 4 甯у姩浣滐紝璇诲彇閬ユ祴锛岃绠?reward/done锛屾姄鍙栫敾闈紝骞惰繑鍥烇細

```text
observation, reward, terminated, truncated, info
```

   - `info` 涓寘鍚畬鏁撮仴娴嬨€佸姩浣滃悕鍜?reward components銆?
   - 鍘熸殏鍋滆彍鍗?TRY AGAIN 閫昏緫淇濈暀涓?`reset_via_menu()`銆?
   - 鏂板 `close()`銆?

7. `test.py`锛?
   - 鑷姩鑿滃崟娴嬭瘯鏀圭敤 `reset_via_menu()`銆?
   - 鎵嬪姩鍔ㄤ綔娴嬭瘯鏀圭敤 `hold()`锛岄伩鍏嶈璋冪敤鏂扮殑璁粌 `step()`銆?

8. 鏂板 `environment_test.py`锛?
   - 鐢ㄤ簬鐪熷疄娴嬭瘯 `reset()`銆乣step()`銆乺eward銆佺敾闈㈣娴嬪拰 done銆?
   - 榛樿鎵ц 5 娆″姞閫熷姩浣溿€?

## 鏈疆娴嬭瘯缁撴灉

1. Python 闈欐€佹鏌ワ細
   - `config.py`銆乣observation.py`銆乣reward.py`銆乣enviroment.py`銆乣test.py`銆乣environment_test.py`銆乣bridge_test.py` 鍏ㄩ儴閫氳繃 `py_compile`銆?

2. 浣跨敤妯℃嫙 reader 娴嬭瘯 `reset/step`锛?
   - reset 杩斿洖 `(100,100)` 瑙傛祴銆?
   - step 杩斿洖 `(100,100)` 瑙傛祴銆乺eward 鍜屽畬鏁?info銆?
   - 鍔ㄤ綔鎸佺画鏃堕棿绾︿负 `4 / 59.7275 = 0.067 s`銆?

3. 浣跨敤鍚堟垚閬ユ祴娴嬭瘯 reward锛?
   - lap 0 鈫?cp 4锛歱rogress reward 涓?4锛屾椂闂存儵缃氱害 -0.05锛屾€?reward 绾?3.95銆?
   - 杩涘叆涓嬩竴鍦堬細progress +25銆乴ap +5锛屾€?reward 绾?29.95銆?
   - 瀹岃禌锛歭ap reward + finish reward锛屾€?reward 涓?35.0銆?

4. 瀹為檯杩愯 `environment_test.py --steps 5 --action 1`锛?
   - `Initial observation` 涓?`(100,100)`锛屽儚绱犺寖鍥?0鈥?55銆?
   - 5 姝ュ潎鎴愬姛杩斿洖鏂拌娴嬪拰 reward銆?
   - `speed` 浠?363 涓婂崌鍒?405銆?
   - 5 姝?reward 绾︿负 -0.055 鍒?-0.023锛宍done/trunc=False`銆?
   - reward 涓鸿礋鐨勫師鍥犳槸杩欎竴娈佃繕娌℃湁閫氳繃 checkpoint锛屼富瑕佸彧鏈夋椂闂存儵缃氥€?

## 褰撳墠宸茬煡闂

1. 褰撳墠 `mgba_start.state` 鏄涓€鍦堝凡缁忚窇浜嗙害 31 绉掋€乣place=7`锛堢鍏悕锛夌殑鐘舵€併€?
   - 鍙互澶嶇幇锛屼絾涓嶉€傚悎浣滀负鍏钩璁粌璧风偣銆?
   - 闇€瑕佹敼鐢?`--prestart` 鍦ㄥ€掕鏃朵寒鐏墠閲嶆柊淇濆瓨銆?

2. prestart state 姣忔 reset 閮戒細绛夊緟鍊掕鏃剁粨鏉燂紝璁粌閫熷害浼氭瘮 active state 鎱€?
   - 杩欐槸鍏钩璧疯窇鍜岃缁冩晥鐜囦箣闂寸殑鍙栬垗銆?
   - 鍚庣画鍙互鍚屾椂淇濈暀 active 涓?prestart 涓や唤 state锛屾寜瀹為獙闇€瑕侀€夋嫨銆?

3. 鏂扮殑 `prestart` 妯″紡灏氭湭瀹屾垚鐪熷疄淇濆瓨楠岃瘉銆?

4. 褰撳墠 DQN 杩樻病鏈夊紑濮嬪疄鐜般€?

## GitHub 浠撳簱鍚屾

1. 宸插皢 `Project2` 涓櫎 ROM銆佹ā鎷熷櫒銆乣.sav`銆乣Windows.zip`銆佺紦瀛樸€佹棩蹇椼€佽皟璇曟埅鍥俱€乧heckpoint 鍜屽弬鑰?save data 澶栫殑 29 涓枃浠朵笂浼犲埌璇剧▼浠撳簱鐨?`Project2/` 鐩綍銆?
2. 瀵瑰簲鎻愪氦涓?`2018a4c Add Mario Kart mGBA RL development files`銆?
3. 26 鏃ユ柊澧炵殑 `enviroment.py`銆乣reward.py`銆乣bridge_test.py`銆乣environment_test.py` 绛夋敼鍔ㄧ洰鍓嶈繕娌℃湁鍐嶆鎻愪氦鍜屾帹閫併€?

## 涓嬩竴姝?

1. 杩愯 `bridge_test.py --prestart`锛屽湪浜伅鍓嶄繚瀛樻柊鐨勫叕骞宠捣璺?state銆?
2. 閲嶆柊杩愯 `environment_test.py`锛岀‘璁?prestart state 鑳界粡杩囧€掕鏃跺苟杩涘叆鏈夋晥姣旇禌銆?
3. prestart 楠岃瘉閫氳繃鍚庯紝鏇存柊 GitHub 浠撳簱銆?
4. 寮€濮嬪疄鐜?`agent.py`銆乣train.py` 鍜?`evaluate.py`锛屽厛璁粌鍗曡禌閬撳熀绾?DQN銆?

## 闃舵 A 鏀跺熬鎬荤粨

### prestart 鍒ゅ畾璋冭瘯

1. 绗竴娆′娇鐢?GDI 鎶撳浘鏃跺彧寰楀埌娓告垙宸︿笂瑙掑眬閮紝宸叉敼涓?mGBA 鍘熺敓 `emu:screenshot()`锛岀幇鍦ㄧǔ瀹氬緱鍒板畬鏁?`240脳160` 鐢婚潰銆?

2. 鍓嶅嚑娆?prestart 淇濆瓨璇妸鏆傚仠鑿滃崟瀛樿繘鍘伙紝鍘熷洜鏄殏鍋滆彍鍗曞拰鍊掕鏃堕樁娈电殑閮ㄥ垎閬ユ祴鍊奸潪甯哥浉浼硷細
   - 鏆傚仠鍜屽€掕鏃堕兘鍙兘鍑虹幇 `speed=0`锛?
   - `lap` 鍦ㄨ秺杩囪捣璺戠嚎鍓嶉兘鍙兘鏄?`2005`锛?
   - `race_state` 鍙兘涓?113 鎴?117锛?
   - 鏆傚仠鏃?`terrainType` 鍙兘宸茬粡鏄?2锛?
   - 鍥犳鍙湅鍗曞抚閬ユ祴鏃犳硶鍙潬鍖哄垎銆?

3. 鏈€缁堥噰鐢ㄨ繛缁抚鍒ゆ柇锛?
   - 鏆傚仠鑿滃崟鐨?`time` 淇濇寔涓嶅彉锛?
   - 閫夋嫨 `TRY AGAIN` 鍚?`time` 寮€濮嬪闀匡紱
   - prestart 鍒ゅ畾瑕佹眰 `speed<100`銆乣0<time<500`銆乣lap=0/鏈垵濮嬪寲`锛屼笖褰撳墠 `time > previous.time`銆?

4. `bridge_test.py` 鐜板湪浼氭妸鏁翠釜绛夊緟杩囩▼鍐欏叆 `ReinforceLearning/log/bridge_*.log`锛屽寘鎷細
   - Pause/menu baseline锛?
   - 姣忔 Waiting 鏍锋湰锛?
   - Before锛?
   - SAVE銆丼HOT銆丩OAD锛?
   - After銆?

5. 鎴愬姛淇濆瓨鐨勫叕骞宠捣璺?state锛?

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

瀵瑰簲鐨?`capture_test.bmp` 鏄剧ず鐨勬槸璧疯窇鏍煎拰鍊掕鏃剁敾闈紝HUD 涓?`Lap 1/3`銆乣Time 0'00"16`锛屼笉鏄殏鍋滆彍鍗曘€?

6. 褰撳墠 `mgba_start.state` 澶у皬绾︿负 `78965` 瀛楄妭锛屾槸鏂扮殑 prestart state銆?

### environment reset/step 淇

1. 鏈€鍒?`reset()` 浼氱瓑寰?`lap=0`锛屼絾 prestart state 鐨?`lap=2005`锛屽苟涓?reset 涓嶄細涓诲姩韪╂补闂紝鎵€浠ヨ溅姘歌繙鍋滃湪璧疯窇绾垮悗锛屾渶缁堣秴鏃躲€?

2. 鐜板湪 `reset()` 鐨勮涓烘敼涓猴細
   - 鍔犺浇 `mgba_start.state`锛?
   - 璇诲彇 prestart 閬ユ祴锛?
   - 杩斿洖璧疯窇鍓?鍊掕鏃剁敾闈㈣娴嬶紱
   - 涓嶈姹傚湪 reset 鍐呭畬鎴愯捣姝ワ紱
   - 鐪熸璧锋鐢卞悗缁?`step()` 鎵ц銆?

3. `step()` 鐜板湪浣跨敤鍙厤缃殑 `action_seconds`锛?
   - 榛樿 `config.ACTION_SECONDS=0.2`锛?
   - 鍙€氳繃 `MarioKartEnvironment(action_seconds=...)` 璁剧疆锛?
   - `environment_test.py` 鏀寔 `--hold-seconds`銆?

4. 5 姝ョ煭娴嬭瘯鏇惧嚭鐜帮細

```text
time=36 鈫?121
speed=4 鈫?20
lap=2005
```

杩欏苟涓嶆槸鐜澶辫触锛岃€屾槸鍊掕鏃跺皻鏈粨鏉熴€傚鍔犲姩浣滀繚鎸佹椂闂村悗锛岀敤鎴峰疄娴嬬‘璁よ溅杈嗚兘澶熸槑鏄捐捣姝ャ€?

5. 褰撳墠 `environment_test.py` 宸查獙璇侊細

```text
observation shape=(100,100)
reward 鍙繑鍥?
terminated / truncated 鍙繑鍥?
speed / lap / cp / time 鍙鍙?
```

### 褰撳墠闃舵 A 缁撹

闃舵 A 鐨勫簳灞傞摼璺凡缁忓熀鏈畬鎴愶細

1. mGBA 鈫?Python 鐨勮繛鎺ャ€侀仴娴嬭鍙栧拰鍛戒护鍝嶅簲鍙敤锛?
2. state 淇濆瓨/鍔犺浇鍙敤锛?
3. 鍘熺敓鐢婚潰鎴浘鍜?`100脳100` 鐏板害瑙傛祴鍙敤锛?
4. prestart 鍏钩璧疯窇鐘舵€佸彲鐢紱
5. `reset` 鑳藉洖鍒拌捣璺戝墠鐘舵€侊紱
6. `step` 鑳芥墽琛屽姩浣滃苟杩斿洖 `observation/reward/terminated/truncated/info`锛?
7. reward 鐨?progress銆乴ap銆乫inish銆亀all銆乼errain銆乥ackwards銆乼ime銆乻tuck 鍒嗛噺宸茬粡鎺ュ叆锛?
8. 鍔ㄤ綔淇濇寔鏃堕棿宸插彲鎸夋祴璇曢渶瑕佽皟鏁淬€?

闃舵 A 浠嶆湭瀹屾垚鐨勫唴瀹癸細

1. 杩樻病鏈夊畬鎴愭暣鍦烘瘮璧涚骇鍒殑闀挎椂闂寸ǔ瀹氭€ф祴璇曪紱
2. 杩樻病鏈夊畬鎴愬鍦?finish銆乻tuck銆佸閮?reset 鍜屽紓甯哥姸鎬佺殑绯荤粺鎬ф祴璇曪紱
3. 褰撳墠鎴浘浣跨敤 PNG 鏂囦欢锛岄€氫俊鍜?I/O 寮€閿€杈冨ぇ锛屾帶鍒堕鐜囦粛鍙楅檺鍒讹紱
4. DQN銆佽缁冨惊鐜拰璇勪及绋嬪簭灏氭湭寮€濮嬨€?

### 浠ｇ爜瀹℃煡鎻愮ず

鍚庣画澶栭儴妯″瀷瀹℃煡 `ReinforceLearning/src` 鏃讹紝寤鸿閲嶇偣妫€鏌ワ細

1. `enviroment.py` 鐨勬枃浠跺悕鎷煎啓鍜?`_wait_for_active()` 閬楃暀鏂规硶锛?
2. `reset()` 鎺ュ彈 prestart `lap=2005` 鐨勮竟鐣屾槸鍚︿负棰勬湡锛?
3. `race_state=4/117` 鍦ㄦ殏鍋滃拰瀹岃禌鏃跺彲鑳介噸鍙狅紱
4. `ACTION_SECONDS=0.2` 涓庤鏂囩洰鏍?4 甯?`鈮?.067s` 鐨勬潈琛★紱
5. `reward.py` 鐨?lap=3 瀹岃禌銆乴ap=0 璧峰鍜?finish reward 鏄惁閲嶅锛?
6. `ScreenCapture` GDI 宸蹭笉鏄缁冮粯璁よ矾寰勶紝鏄惁闇€瑕佷繚鐣欙紱
7. `TELEMETRY_VERIFIED=False` 鏄惁搴斿湪鏈疆澶氬湀娴嬭瘯鍚庢敼涓?True锛?
8. `info["reason"]` 鍦ㄦ甯?step 涓€氬父涓?None锛屾槸鍚﹂渶瑕佸鍔?`"racing"` 鍘熷洜銆?

### 鏂板鏂囨。

宸叉柊澧?`note/Reward.md`锛岃褰曞綋鍓嶅鍔卞嚱鏁扮殑鎬诲叕寮忋€佹潈閲嶃€乧heckpoint銆乴ap銆乫inish銆佺鎾炪€佸湴褰€侀€嗚銆佹椂闂淬€佸崱浣忋€佽秴鏃跺拰宸茬煡闄愬埗銆?

### 涓嬩竴闃舵

闃舵 A 瀹屾垚鍚庤繘鍏ラ樁娈?B锛?

1. 瀹炵幇 `agent.py` 鐨?DQN 缃戠粶銆佺粡楠屽洖鏀惧拰鐩爣缃戠粶锛?
2. 瀹炵幇 `train.py` 鐨?episode 寰幆銆乪psilon 鎺㈢储銆佹棩蹇楀拰 checkpoint锛?
3. 瀹炵幇 `evaluate.py` 鐨勭嫭绔嬭瘎浼帮紱
4. 鍏堣缁?Peach Circuit 鍗曡禌閬擄紱
5. 璁粌杈撳叆浣跨敤 100脳100 鐏板害鐢婚潰锛岄仴娴嬪彧鐢ㄤ簬 reward銆乨one 鍜岃皟璇曘€?

### 闃舵 A 瀹℃煡淇

鏈疆杩涗竴姝ユ鏌ヤ簡 `ReinforceLearning/src`锛屽畬鎴愪互涓嬩慨澶嶏細

1. `reward.py` 鐨?finished 鍒ゅ畾澧炲姞 `lap == TOTAL_LAPS` 鏉′欢锛岄伩鍏嶆殏鍋滆彍鍗曠殑 `race_state=117` 琚鍒や负瀹岃禌銆?
2. `bridge_test.py` 鍦ㄤ繚瀛?prestart/active state 鏃跺悓鏃跺啓鍏?`mgba_start.json` 鍏冩暟鎹€?
3. `enviroment.py` 鍦ㄥ姞杞?state 鍚庢鏌ュ厓鏁版嵁涓殑 `track/lap/cp/place/race_state`锛岀姸鎬佷笉鍖归厤鏃舵嫆缁?reset銆?
4. 鍒犻櫎宸茬粡涓嶅啀浣跨敤涓斾細閿欒绛夊緟 `lap=0` 鐨?`_wait_for_active()` 鍜岀浉鍏冲父閲忋€?
5. 淇 `config.py` 椤堕儴浠嶅啓鐫€ Time Trial 鐨勬棫璇存槑銆?
6. `test2.py` 鐨勭畝娲佹棩蹇楄澧炲姞 `courseType` 鍜岄浂鍩?`place`锛屼究浜庡悗缁牎鍑嗐€?
7. 妫€鏌ユ椂鍙戠幇 `test2.py` 鏍煎紡淇敼寮曞叆缂╄繘閿欒锛屽凡淇銆?
8. `automatic.py`銆乣bridge_test.py`銆乣config.py`銆乣enviroment.py`銆乣environment_test.py`銆乣observation.py`銆乣reward.py`銆乣test.py`銆乣test2.py` 鍏ㄩ儴閲嶆柊閫氳繃 `py_compile`銆?
9. 浣跨敤鍚堟垚閬ユ祴楠岃瘉锛?
   - `lap=2005, race_state=117` 涓嶄細鍐嶈Е鍙?finish锛?
   - `lap=3, race_state=4` 浼氭甯歌繑鍥?terminated锛?
   - 鍏冩暟鎹尮閰嶆椂 reset 鎴愬姛锛屽厓鏁版嵁涓嶅尮閰嶆椂鎶涘嚭閿欒銆?
10. `start_time_trial()` 鏈疄鐜版椂鏀逛负鏄庣‘鎶涘嚭 `NotImplementedError`锛岄伩鍏嶈皟鐢ㄥ悗闈欓粯鏃犲姩浣溿€?

褰撳墠 `checkpoints/mgba_start.json` 宸叉牴鎹垚鍔熶繚瀛樼殑 prestart 鏁版嵁鍒涘缓锛岃褰曪細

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

### 闃舵 A smoke test 瀹屾垚

1. 浣跨敤鍙傛暟锛?

```text
python environment_test.py --steps 60 --action 1 --hold-seconds 0.25
```

2. 娴嬭瘯缁撴灉锛?
   - 鎴愬姛鍔犺浇 prestart state锛?
   - state 鍏冩暟鎹牎楠岄€氳繃锛?
   - 鍊掕鏃舵甯哥粨鏉燂紱
   - 杞﹁締鑳藉鍚戝墠璧锋骞舵寔缁椹讹紱
   - observation銆乼elemetry銆乺eward 鍜?done 鎺ュ彛鍧囦繚鎸佹甯革紱
   - 鐢ㄦ埛纭鏈疆 smoke test 娌℃湁鍙戠幇闂銆?

3. 闃舵 A 鑷虫瀹屾垚锛屽綋鍓嶇幆澧冨彲浠ヤ綔涓?DQN 璁粌鐨勫熀纭€鎺ュ彛銆?

4. 涓嬩竴闃舵涓洪樁娈?B锛?
   - 瀹炵幇 `agent.py` 鐨?DQN锛?
   - 瀹炵幇 `train.py`锛?
   - 瀹炵幇 `evaluate.py`锛?
   - 棣栧厛鍦?Peach Circuit 鍗曡禌閬撹缁冨熀绾挎ā鍨嬨€?

### 濂栧姳鍑芥暟璁ㄨ涓庡凡瀹炴柦淇敼

1. 鍦堟暟濂栧姳鏀逛负閫愬湀閫掑锛?

```text
lap 0 鈫?1锛?5.25
lap 1 鈫?2锛?5.50
lap 2 鈫?3锛?5.75
```

瀹炵幇涓娇鐢?`危(5.0 + 0.25 脳 k)`锛屾敮鎸佹瘮璧涚粨鏉熸椂涓€娆¤法瓒婂鍦堟椂閫愬湀琛ュ彂銆?

2. 鏂板閲戝竵濂栧姳锛?

```text
coin_reward = 0.1 脳 max(0, coins_t - coins_{t-1})
```

閲戝竵鍑忓皯鏃朵笉棰濆澶勭綒锛岄伩鍏嶅拰纰版挒鎯╃綒閲嶅锛況eset 鍚庨噸鏂板缓绔嬮噾甯?baseline銆?

3. `backwards` 鏆備笉淇敼銆傚綋鍓嶅彧纭锛?
   - `isGoingBackwards` 鐨勮娴嬪€间负 0銆?銆?6銆?4锛?
   - 鍗佸叚杩涘埗涓?`0x00/0x08/0x10/0x18`锛屾洿鍍忎袱涓竷灏斾綅鑰屼笉鏄繛缁搴︼紱
   - 璁烘枃鍙鏄?16/24 琛ㄧず鏂瑰悜閿欒锛?/8 琛ㄧず姝ｅ父锛?
   - `0x10` 浣嶅搴旀柟鍚戦敊璇紝`0x08` 浣嶅湪涓ょ粍涓兘鍑虹幇浣嗚涔夋湭鐭ワ紱
   - 灏氭湭璇佹槑 24 姣?16 鈥滄洿鍙嶅悜鈥濓紝鍥犳闇€瑕佸厛纭杩欎袱涓€兼槸鍚﹀彧鏄垎绫讳唬鐮併€?

4. `Reward.md`銆乣Presentation.md` 鍜?reward 娴嬭瘯宸插悓姝ユ洿鏂般€?

### backwards 楂橀鏃ュ織鍒嗘瀽

1. 浣跨敤 `backwards_test.py --seconds 120` 璁板綍锛屽疄闄呰幏寰?342 涓牱鏈紝绾?39.9 绉掋€?
2. 鐢ㄦ埛鍓嶅崐娈佃繘琛屼簡宸﹁浆 360掳 鍜屽彸杞?360掳銆?
3. `isGoingBackwards` 杩炵画鍖烘锛?
   - 0锛氱害 0鈥?3.0 绉掞紱
   - 16锛氱害 13.1鈥?4.6 绉掞紝宸﹁浆骞惰繘鍏ヨ崏鍦帮紱
   - 8锛氱害 14.7鈥?8.1 绉掞紝鍥炲埌閬撹矾骞剁户缁椹讹紱
   - 24锛氱害 18.2鈥?9.8 绉掞紝鍙宠浆鍔犻€熷苟杩涘叆鑽夊湴锛?
   - 8/24 鍦ㄥ彸杞ぇ鍦堜腑浜ゆ浛锛?
   - 8锛氱害 22.8鈥?5.1 绉掞紱
   - 24锛氱害 35.3鈥?9.9 绉掞紝鏃犳寜閿苟鍋滃湪鑽夊湴銆?
4. 鎴浘缁撴灉锛?
   - `back=0` 娌℃湁 `REVERSE` 璀﹀憡锛?
   - `back=8`銆乣16`銆乣24` 閮藉彲鑳芥樉绀?`REVERSE` 鎴?Lakitu 璀﹀憡銆?
5. 缁撹锛?
   - 璁烘枃涓€? 姝ｅ父銆?6/24 閿欒鈥濈殑鍒嗙被涓嶈冻浠ヨВ閲婃湰娆℃埅鍥撅紱
   - 0x00/0x08/0x10/0x18 鏇村儚涓や釜甯冨皵浣嶈€屼笉鏄繛缁搴︼紱
   - 鍒濇鍋囪 `0x10` 鏄€嗗悜鏍囧織锛宍0x08` 鍙兘涓?Lakitu/璀﹀憡鏄剧ず鏈夊叧锛屼絾灏氭湭纭銆?
6. `backwards_test.py` 宸插鍔?`place`銆乣lakituOnScreen`銆乣coins` 鍜?`hit` 瀛楁锛屼笅涓€娆¤褰曞彲浠ラ獙璇佽鍋囪銆?
7. 椤圭洰鍐冲畾褰撳墠浠嶆寜璁烘枃鍙ｅ緞澶勭悊 reward锛?
   - 0/8 瑙嗕负鏂瑰悜姝ｅ父锛?
   - 16/24 瑙嗕负鏂瑰悜閿欒锛?
   - 16/24 閮戒娇鐢?`-0.5 / 绉抈锛屼笉鍋氳繛缁簩娆℃儵缃氾紱
   - 鎴浘涓殑寮傚父鎻愮ず淇濈暀涓哄悗缁爺绌讹紝涓嶆敼鍙樺綋鍓嶅鍔便€?

### 濂栧姳瑙勫垯鏈€缁堢‘璁?

鏈疆濂栧姳鍑芥暟鏈€缁堥噰鐢細

1. 鍦堟暟濂栧姳閫愬湀閫掑锛?

```text
lap 0 鈫?1锛?5.25
lap 1 鈫?2锛?5.50
lap 2 鈫?3锛?5.75
```

2. 閲戝竵濂栧姳锛?

```text
coin_reward = 0.1 脳 max(0, coins_t - coins_{t-1})
```

3. `backwards` 鎸夊師濮嬭鏂囧鐞嗭細

```text
0/8   鈫?鏂瑰悜姝ｅ父锛?
16/24 鈫?鏂瑰悜閿欒锛?0.5 / 绉?
```

16 鍜?24 浣跨敤鐩稿悓鎯╃綒锛屼笉灏?0鈫?鈫?6鈫?4 瑙ｉ噴涓鸿繛缁弽鍚戠▼搴︼紝涔熶笉浣跨敤浜屾鍔犳潈銆?

4. 宸查€氳繃娴嬭瘯锛?

```text
back=0  鈫?0.0
back=8  鈫?0.0
back=16 鈫?-0.5
back=24 鈫?-0.5
lap 閫愬湀濂栧姳鍒嗗埆涓?5.25 / 5.50 / 5.75
閲戝竵澧炲姞 1 濂栧姳 +0.1
```

5. 楂橀鎴浘閲?`back=8` 鍋跺皵鍑虹幇 `REVERSE`/Lakitu 鎻愮ず鐨勭幇璞′粛淇濈暀鍦?`progressing.md` 鍜?`backwards_test.py` 涓紝浣滀负鍚庣画瀛楁鐮旂┒璧勬枡锛屼絾涓嶆敼鍙樺綋鍓嶅鍔辫鍒欍€?

### Phase B锛欴QN 浠ｇ爜楠ㄦ灦

1. 鏂板 `agent.py`锛?
   - `QNetwork`锛氳緭鍏ュ崟閫氶亾鍘熺敓 `240脳160` 鐏板害鍥撅紝鏁扮粍褰㈢姸涓?`(160,240)`锛?
   - 涓夊眰鍗风Н + 鍏ㄨ繛鎺?Q 澶达紱
   - `ReplayBuffer`锛氫互 uint8 瀛樺偍鐘舵€佸拰涓嬩竴鐘舵€侊紱
   - `DQNAgent`锛歟psilon-greedy銆佺洰鏍囩綉缁溿€丠uber loss銆佹搴﹁鍓€丄dam 鍜?checkpoint锛?
   - `load_policy()`锛氫緵璇勪及鍔犺浇 greedy policy銆?

2. 鏂板 `train.py`锛?
   - 杩炴帴 mGBA 鐜锛?
   - 姣忎釜 episode 浣跨敤 prestart state reset锛?
   - 璁板綍 step/episode JSONL 鏃ュ織锛?
   - 淇濆瓨 `dqn_latest.pt` 鍜?`dqn_best.pt`锛?
   - 鏀寔 resume銆佽澶囥€乥uffer銆乥atch銆佸涔犵巼銆佸姩浣滀繚鎸佹椂闂村拰 timesteps 閰嶇疆銆?

3. 鏂板 `evaluate.py`锛?
   - 鍔犺浇 checkpoint锛?
   - 浣跨敤 greedy action锛?
   - 杈撳嚭 episode reward銆佹鏁般€乴ap銆乧p銆乸lace锛?
   - 杈撳嚭 evaluation JSONL 鏃ュ織銆?

4. 閰嶇疆鏇存柊锛?
   - `TRAINING["features_dim"]=512`锛?
   - `CONTROL_HZ=2`锛宍ACTION_SECONDS=0.5`锛岀害绛変簬 30 涓?0fps甯э紱`TRAINING["action_seconds"]` 浣跨敤鍚屼竴鍊硷紱
   - buffer 榛樿 `10000`锛屾帶鍒跺弻浠藉師鐢?240脳160 鐘舵€佺殑鍐呭瓨鍗犵敤锛?
   - checkpoint 鍜?log 闂撮殧杩涘叆閰嶇疆銆?

5. 宸插畬鎴愭祴璇曪細
   - CNN 鍓嶅悜杈撳嚭褰㈢姸姝ｇ‘锛?
   - ReplayBuffer 閲囨牱鍜?DQN 鏇存柊鍙墽琛岋紱
   - CPU 鍜?CUDA 鍓嶅悜/璁粌鍧囧彲杩愯锛?
   - checkpoint 淇濆瓨/鍔犺浇鍜?`load_policy()` 鍙繍琛岋紱
   - 浣跨敤 FakeEnv 娴嬭瘯浜?`train.py` 鐨?step/episode 寰幆銆佹棩蹇楀拰 best/latest checkpoint锛?
   - 浣跨敤 FakeEnv 娴嬭瘯浜?`evaluate.py` 鐨?greedy evaluation銆?

6. 褰撳墠灏氭湭杩涜鐪熷疄 mGBA 闀挎椂闂磋缁冿紱涓嬩竴姝ュ厛鍋氱煭璁粌 smoke test銆?

### 璁粌閰嶇疆鍜屼复鏃舵枃浠舵竻鐞?

1. 瑙傛祴杈撳叆鏀逛负鍘熺敓 `240脳160`锛岀綉缁滄暟缁勫舰鐘朵负 `(160,240)`銆?
2. ReplayBuffer 鏆傛椂闄嶄负 `10000`锛屾帶鍒跺弻浠藉師鐢熺姸鎬佺殑鍐呭瓨鍗犵敤銆?
3. 鎺у埗绛栫暐閲囩敤淇濆畧鐨?2 Hz锛?

```text
CONTROL_HZ = 2
ACTION_SECONDS = 0.5
ACTION_FRAMES = 30
```

4. `train.py` 鍜?`evaluate.py` 榛樿鍦ㄧ粨鏉熷悗娓呯悊 `ReinforceLearning/tmp/mgba_frame*.png`銆?
5. 闇€瑕佷繚鐣欒皟璇曞浘鍍忔椂鍙姞 `--keep-temp-images`銆?

### 鍔ㄤ綔鎸佺画鏃堕棿绂绘暎鍖栦笌 speed reward

1. 鎺у埗棰戠巼鏀逛负 4 Hz锛?

```text
CONTROL_HZ = 4
CONTROL_SECONDS = 0.25
```

2. DQN 鏈€缁堝姩浣滅┖闂翠负 18 涓鏁ｅ姩浣滐紝宸茬Щ闄?coast 鍜?brake锛?

```text
6 涓姩浣滅粍鍚?脳 鍩虹妗ｄ綅 (0.2, 0.4, 0.5) 绉?
鍔犻€?鍊掕溅瀹為檯鏃堕暱 = 鍩虹妗ｄ綅 脳 1.2
```

鍔ㄤ綔缁勫悎锛?

```text
accelerate
turn_left
turn_right
reverse
drift_left
drift_right
```

绱㈠紩椤哄簭涓衡€滃姩浣滅粍鍚堜紭鍏堛€佹寔缁椂闂存涔嬧€濄€備緥濡傦細

```text
0 accelerate/0.24
1 accelerate/0.48
2 accelerate/0.6
3 turn_left/0.2
4 turn_left/0.4
5 turn_left/0.5
```

3. 鎺㈢储姣斾緥浠?0.3 鎻愰珮鍒?0.8锛岄伩鍏嶇煭璁粌涓繃鏃╁彉鎴?greedy銆?

4. reward 鏂板鏂瑰悜閫熷害椤癸細

```text
normalized_speed = clamp(speed / 1200, 0, 2)
direction = +1 for isGoingBackwards 0/8
            -1 for isGoingBackwards 16/24
speed_reward = 0.1 脳 direction 脳 normalized_speed 脳 seconds
```

5. 缃戠粶鍜岃緭鍏ワ細

   - 杈撳叆鍘熺敓 `240脳160` 鐏板害甯э紱
   - 涓夊眰鍗风Н鍚庢帴 Flatten銆丩inear 512銆丩inear 18锛?
   - 鏃犳睜鍖栥€佹棤 Dropout锛?
   - 杈撳嚭 18 涓?Q-value銆?

6. 鏃?8/24 鍔ㄤ綔 checkpoint 閮戒笉鑳界户缁敤浜庢柊鐨?18 鍔ㄤ綔鐜锛涜瘎浼拌剼鏈凡澧炲姞鍔ㄤ綔鏁伴噺銆佹寔缁椂闂淬€佸€嶇巼鍜屽姩浣滅粍鍚堟鏌ャ€?

7. 宸查€氳繃娴嬭瘯锛?
   - 18 涓姩浣滅储寮曡В鐮佹纭紱
   - speed reward 姝ｅ父鏂瑰悜涓烘銆侀敊璇柟鍚戜负璐燂紱
   - 鍘熺敓 240脳160 杈撳叆鐨勭綉缁滃墠鍚戝拰 GPU DQN 鏇存柊鍙敤锛?
   - 璁粌/璇勪及鑴氭湰閫氳繃缂栬瘧銆?

### 濂栧姳銆乪valuate 鍜屽垵濮?state 鏇存柊

1. 褰撳墠閿欒鏂瑰悜鎯╃綒锛?

```text
backwards      -0.5 鈫?-2.5 / 绉?
wrong speed    -0.1 鈫?-0.5 脳 normalized_speed / 绉?
normal speed    淇濈暀 +0.1 脳 normalized_speed / 绉?
```

2. `evaluate.py` 宸叉洿鏂帮細
   - 鏍￠獙 checkpoint 鐨?action count 鏄惁绛変簬褰撳墠18锛?
   - 姣忎竴姝ュ啓鍏?action_index銆乤ction銆乨uration銆乺eward銆乼elemetry 鍜?loop_hz锛?
   - 姣忓眬缁熻 action distribution 鍜?max cp锛?
   - 榛樿璇勪及鍚庢竻鐞嗕腑闂?PNG銆?

3. Reference 鐨?Gym Retro state 璺嚎灏濊瘯鍚庝細瀵艰嚧宕╂簝锛屼笉閲囩敤锛?
   - 鏂囦欢鏈韩鏄?gzip 鍘嬬缉鐘舵€侊紱
   - 瑙ｅ帇鍚庡ご閮ㄧ湅璧锋潵绫讳技 mGBA state锛屼絾瀹為檯鍔犺浇涓嶅彲闈狅紱
   - 涓嶅啀浣跨敤 Reference 鍒濆鐘舵€併€?

4. 鏈€缁堜笉杩佺Щ鍒?Time Trial锛岀户缁娇鐢ㄧ幇鏈?Race prestart state銆?

5. 鏂板閲嶅鍔ㄤ綔鎯╃綒锛?
   - 杩炵画閫夋嫨鍚屼竴鏂瑰悜鐨勮浆鍚戞垨婕傜Щ鍔ㄤ綔鏃舵墸 `-0.2 / step`锛?
   - `turn_left 鈫?drift_left` 鎴?`turn_right 鈫?drift_right` 涔熶細瑙﹀彂锛?
   - 杩炵画鍔犻€熶笉鎵ｏ紱
   - 鍔ㄤ綔鎸佺画鏃堕棿鍙樺寲涓嶄細缁曡繃璇ユ儵缃氥€?

6. 璁粌鏃ュ織鏂板 `episode_return` 鍜岀疮璁?`episode_components`銆傜鎾炰粛鐒跺彧鍦ㄤ簨浠跺彂鐢熸椂鎵ｄ竴娆?`-10`锛屼絾绱鏃ュ織浼氭寔缁樉绀虹鎾炴€绘崯澶憋紝閬垮厤鎶婂崟姝?reward 鍥炲埌鎺ヨ繎0璇涓烘暣浣撳彉濂姐€?

7. 鏃х殑 8 鍔ㄤ綔 checkpoint 宸茬Щ鍔ㄥ埌锛?

```text
checkpoints/legacy_8action/
```

淇濈暀鐢ㄤ簬鍥炴粴鎴栧姣旓紝浣嗘柊璁粌涓嶄細璇诲彇瀹冧滑锛涗笅涓€娆¤缁冧細鐢熸垚 18 鍔ㄤ綔鐨勬柊 `dqn_latest.pt` 鍜?`dqn_best.pt`銆?

8. 宸插垹闄ょ敓鎴愮殑 `reference_peach_circuit.state`锛孯eference 鍒濆鐘舵€佽矾绾夸笉鍐嶄娇鐢ㄣ€?

9. 鏈€缁堝喅瀹氱户缁娇鐢ㄧ幇鏈夌殑 mGBA prestart state锛?

```text
checkpoints/mgba_start.state
checkpoints/mgba_start.json
```

璇?state 瀵瑰簲 track 35 鐨?Race prestart 鐘舵€侊紝鏆備笉杩佺Щ鍒?Time Trial锛屼篃涓嶄娇鐢?Reference state銆?

### Checkpoint 鍜岀画璁涔?

1. 鏃фā鍨嬫槸 8/24 鍔ㄤ綔杈撳嚭锛屾柊妯″瀷鏄?18 涓姩浣滆緭鍑猴紝褰兼涓嶈兘鐩存帴缁銆?
2. 鏃?`dqn_latest.pt` 鍜?`dqn_best.pt` 宸茬Щ鍔ㄥ埌锛?

```text
checkpoints/legacy_8action/
```

3. 鏂拌缁冧細浠庨浂鍒濆鍖?8鍔ㄤ綔缃戠粶锛屽苟鐢熸垚鏂扮殑 `dqn_latest.pt` 鍜?`dqn_best.pt`銆?
4. 缁浣跨敤 `--resume <checkpoint>`锛沗--timesteps` 琛ㄧず绱鎬昏缁冩鏁帮紝涓嶆槸鏈鏂板姝ユ暟銆?
5. checkpoint 淇濆瓨缃戠粶銆佺洰鏍囩綉缁溿€佷紭鍖栧櫒銆乻teps_done 鍜?best reward锛汻eplayBuffer 涓嶄繚瀛橈紝缁鍚庡厛鐢ㄦ柊鏍锋湰閲嶆柊濉厖銆?

6. 鐢变簬鎸佺画鏃堕棿妗ｄ綅鍐嶆淇敼锛屾棫 24 鍔ㄤ綔妯″瀷涔熷凡绉诲姩鍒帮細

```text
checkpoints/legacy_24action_old_durations/
```

褰撳墠涓嶅啀浣跨敤 `0.2 / 0.4 / 0.6` 杩欑粍鏃ф。浣嶃€?

9. 闅忓悗鍙堝姞鍏ュ姞閫?鍊掕溅 `1.2` 鍊嶆椂闀跨缉鏀撅紝鍥犳 `0.2/0.4/0.6` 妗ｄ綅妯″瀷涔熷凡绉诲姩鍒帮細

```text
checkpoints/legacy_24action_02_04_06/
```

褰撳墠鏈夋晥鍔ㄤ綔鏃堕暱锛?

```text
鍏朵粬鍔ㄤ綔锛?.2 / 0.4 / 0.5 绉?
鍔犻€?鍊掕溅锛?.24 / 0.48 / 0.6 绉?
```

10. 鍒犻櫎 coast 鍜?brake 鍚庯紝鍔ㄤ綔绌洪棿浠?4闄嶄负18锛涘垹闄ゅ墠鐨?4鍔ㄤ綔妯″瀷宸插綊妗ｅ埌锛?

```text
checkpoints/legacy_24action_before_removing_coast_brake/
```

11. Epsilon 璋冨害鍖哄垎棣栨璁粌鍜岀画璁細

```text
棣栨璁粌锛?.0 鈫?0.2
缁锛?  0.6 鈫?0.2
exploration_fraction = 0.8
```

缁鏃?epsilon 鍛ㄦ湡浠?.6閲嶆柊寮€濮嬶紝鎸夋湰娆″墿浣欐鏁拌“鍑忥紝鏈€浣庝繚鎸?.2銆?

12. DQN 缁堟璇箟淇锛?
   - 鐪熸缁堟锛坒inish/abort锛夛細`done=True`锛孴D target 涓?bootstrap锛?
   - 鏃堕棿闄愬埗鎴?stuck 瀵艰嚧鐨?truncation锛歟pisode 浼?reset锛屼絾 transition 鐨?`done=False`锛孴D target 缁х画浣跨敤 `next_state` 鐨勬姌鎵ｆ湭鏉ュ洖鎶ャ€?

渚嬪 checkpoint 璁板綍涓?`steps_done=1000`锛屼笅涓€杞画璁埌2000姝ワ細

```text
remaining = 2000 - 1000 = 1000
epsilon horizon = floor(0.8 脳 1000) = 800
epsilon start = 0.6
epsilon final = 0.2
```

缁鍛戒护涓嶉渶瑕侀澶栦紶 epsilon 鍙傛暟锛岄粯璁ゅ嵆涓婅堪瑙勫垯銆?

### Checkpoint 淇濆瓨鎹熷潖涓庢仮澶?

1. 涓€娆¤缁冧腑鏂鑷?`dqn_latest.pt` 鎹熷潖锛宍torch.load` 鎶ワ細

```text
PytorchStreamReader failed locating file data/7: file not found
```

2. 妫€鏌ュ彂鐜?`dqn_best.pt` 浠嶅彲鍔犺浇锛屼笖 steps_done=2331銆?8鍔ㄤ綔銆佹寔缁椂闂村拰 reward metadata 閮藉吋瀹广€?
3. 鎹熷潖鏂囦欢宸蹭繚鐣欏埌 `checkpoints/corrupt/dqn_latest_corrupt_20261126_221101.pt`銆?
4. 宸蹭粠鏈夋晥 `dqn_best.pt` 鎭㈠鏂扮殑 `dqn_latest.pt`锛屽彲浠ョ户缁缁冦€?
5. `DQNAgent.save()` 宸叉敼涓哄師瀛愪繚瀛橈細
   - 鍏堝啓 `.pt.tmp`锛?
   - 鎴愬姛鍚庣敤 `os.replace` 鏇挎崲姝ｅ紡鏂囦欢锛?
   - 浠ュ悗璁粌涓柇涓嶄細鐩存帴鐮村潖鏃х殑 latest checkpoint銆?

### 濂栧姳鏉冮噸鏈€缁堟斁澶?

鏈疆鍐嶆鎻愰珮閿欒琛屼负鍜岀鎾炴儵缃氾細

```text
backwards       -1.25 鈫?-2.5 / 绉?
wrong speed     -0.25 鈫?-0.5 脳 normalized_speed / 绉?
correct speed    淇濇寔 +0.1 脳 normalized_speed / 绉?
wall            -1.0 鈫?-10.0 / collision
```

鍥犳褰撳墠锛?

- 閿欒鏂瑰悜閫熷害鎯╃綒鏄纭柟鍚戦€熷害濂栧姳鐨?鍊嶏紱
- 纰版挒鎯╃綒姣斿垵濮嬬増鏈珮10鍊嶏紱
- 閲嶅杞悜鎯╃綒褰撳墠涓?`-0.2 / repeat step`锛屽彧閽堝杩炵画鍚屾柟鍚戣浆鍚?婕傜Щ銆?

### 浠绘剰閫熷害纰版挒鍜屽弽鍚?

1. 纰版挒妫€娴嬫敼涓哄彧妫€娴?`hit` 鐨勪笂鍗囨部锛?

```text
previous.hit != 1 and current.hit == 1
```

涓嶅啀妫€鏌?`speed` 鎴?`boosting`锛屽洜姝や换浣曢€熷害銆佷换浣?Boost 鐘舵€佷笅鐨勬柊纰版挒閮戒細鎵?`-10`銆?

2. 璁粌鍜岃瘎浼?step 鏃ュ織鏂板锛?

```text
hit
boosting
```

渚夸簬鏍告煡纰版挒浜嬩欢鏄惁琚纭噰鏍枫€?

3. 鍙嶅悜鎯╃綒鏈韩涓庨€熷害鏃犲叧锛氬彧瑕?`isGoingBackwards=16/24`锛屽氨鎸夋椂闂寸疮璁?`-2.5 / 绉抈锛涢€熷害闈為浂鏃跺啀鍙犲姞閿欒鏂瑰悜閫熷害鎯╃綒銆?

4. 鏂板 reward 鍒嗛噺锛?

```text
start:       +2.0锛屼粠 prestart 杩涘叆 lap=0, cp=0
backtrack:   -1.0 脳 涓㈠け鐨?checkpoint progress
low_speed:   -0.2 脳 ((300 - abs(speed))/300)虏 / 绉?
```

璧疯窇濂栧姳姣忎釜 episode 鍙彂鏀句竴娆★紱鍊掗€€ checkpoint 鍙湪 progress 瀹為檯涓嬮檷鏃舵墸涓€娆★紱浣庨€熺綒鍦?speed<300 鏃舵寜鏃堕棿绱锛?

```text
speed=0    鈫?-0.2 / 绉?
speed=150  鈫?-0.05 / 绉?
speed鈮?00  鈫?0
```

### isGoingBackwards=8 鍥炶皟

鏍规嵁璁烘枃鍜屾渶鏂板鐓э紝鏈€缁堟仮澶嶄负锛?

```text
0/8     鈫?鏂瑰悜姝ｅ父
16/24   鈫?鏂瑰悜閿欒
```

瀹炵幇鏂瑰紡鏄仮澶?`BACKWARDS_THRESHOLD = 15`銆傚洜姝わ細

```text
backwards penalty: -2.5 / 绉?  (16/24 鎴栬礋 signed_speed)
wrong-speed penalty: -0.5 脳 normalized_speed / 绉?
normal-speed reward: +0.1 脳 normalized_speed / 绉? (0/8 涓旈€熷害闈炶礋)
```

鍚屾椂锛宍start`銆乣progress`銆乣lap` 鍜?`finish` 濂栧姳閮藉鍔犱簡鏂瑰悜闂ㄦ帶锛氭柟鍚戦敊璇椂涓嶅啀鍙戞斁杩欎簺鍓嶈繘绫诲鍔憋紝閬垮厤杞﹁締鏂滅┛璧疯窇绾胯幏寰?`start=+2` 鍚庣户缁敊璇浆鍚戙€?

### 鍊掕溅閫熷害绗﹀彿淇

璁粌鏃ュ織涓€掕溅鏃跺嚭鐜?`speed=65280/65296`銆傝繖浜涘€兼寜16浣嶆湁绗﹀彿鏁存暟瑙ｉ噴鍚庢槸锛?

```text
65280 鈫?-256
65296 鈫?-240
```

鐜板湪 `config.MEMORY_FIELDS["speed"]` 宸蹭粠 `|u2` 鏀逛负 `|i2`锛屾棩蹇椾細鐩存帴鏄剧ず璐熼€熷害銆俽eward 浠嶄繚鐣欐棤绗﹀彿杈撳叆鐨勫吋瀹硅浆鎹€傝礋鐨?`signed_speed` 浼氾細

- 瑙﹀彂 `backwards` 鎯╃綒锛?
- 杩涘叆閿欒鏂瑰悜閫熷害鎯╃綒锛?
- 涓嶅啀琚?`max(0, speed)` 鎴垚0鑰屾紡濂栥€?

闅忓悗閲嶆柊鐢熸垚浜?Lua bridge锛屽綋鍓?schema 涓?`08a888fb86e5`銆傚悎鎴愰仴娴嬫祴璇曠‘璁わ細

```text
00ff -> -256
f0ff -> -16
```

`RewardCalculator` 鍦ㄨ礋閫熷害杈撳叆涓嬪悓鏃朵骇鐢熻礋鐨?`backwards` 鍜?`speed` 鍒嗛噺锛涘悓涓€閫熷害澶у皬鎸夋甯告柟鍚戣緭鍏ユ椂锛宍speed` 鍒嗛噺涓烘銆傛墍鏈?`ReinforceLearning/src` 涓嬬殑 Python 鏂囦欢宸查噸鏂伴€氳繃 `py_compile`銆?

### 棣栧姩浣滃浐瀹氫负鍔犻€?

鐜鐜板湪鍦ㄦ瘡娆?`reset()` 鍚庣殑绗竴涓喅绛栧己鍒舵墽琛岋細

```text
accelerate / 0.6 s
```

瀵瑰簲鍔ㄤ綔绱㈠紩 `2`銆傜幆澧冨缁堣繑鍥炲疄闄呮墽琛岀殑鍔ㄤ綔绱㈠紩锛岃缁?replay 浣跨敤 `info["action_index"]`锛岄伩鍏嶆妸缃戠粶璇锋眰浣嗘湭鎵ц鐨勫姩浣滃啓鍏ョ粡楠屻€傝缁冨拰璇勪及鏃ュ織鏂板锛?

```text
forced_action
requested_action_index
```

鍚堟垚鐜娴嬭瘯纭锛氱涓€娆¤姹?reverse 鏃跺疄闄呮墽琛?accelerate/0.6锛涚浜屾璇锋眰 reverse 鏃舵甯告墽琛?reverse/0.24銆傛墍鏈夌浉鍏?Python 鏂囦欢宸查€氳繃 `py_compile`銆?

### 璧疯窇璇剧▼涓庡鍔变慨澶?

鏈疆鏍规嵁璁粌璇婃柇瀹屾垚鍥涢」淇敼锛?

1. `isGoingBackwards` 鎭㈠璁烘枃鍙ｅ緞锛歚0/8` 姝ｅ父锛宍16/24` 閿欒锛沗BACKWARDS_THRESHOLD=15`銆?
2. `start`銆乣progress`銆乣lap`銆乣finish` 濂栧姳澧炲姞鏂瑰悜闂ㄦ帶锛屽彧鏈夋柟鍚戞甯镐笖 `signed_speed>=0` 鏃跺彂鏀俱€?
3. 璁粌鏀逛负绱閲岀▼纰戯細绗竴杞?1000 姝ワ紝涔嬪悗 2000銆?000銆?000鈥︹€︽瘡娆″鍔?1000 姝ワ紱榛樿 `total_timesteps=1000`锛岄潪 1000 鍊嶆暟浼氭墦鍗拌鍛娿€?
4. `lap` 鏈垵濮嬪寲鏃跺惎鐢ㄨ捣璺戝姩浣?mask锛屽彧淇濈暀 `accelerate/turn_left/turn_right` 鐨?9 涓姩浣滐紱杩涘叆 `lap=0` 鍚庢仮澶嶅叏閮?18 涓姩浣溿€?

鍚堟垚娴嬭瘯宸查獙璇?`flag8` 涓烘甯搞€乣flag16` 涓嶈幏寰楄捣璺戝鍔便€佽捣璺戦樁娈?reverse 琚樆姝紱鎵€鏈夌浉鍏?Python 鏂囦欢閫氳繃 `py_compile`銆?

### 鍔犳潈鎺㈢储

涓洪伩鍏?epsilon 闅忔満闃舵澶ч噺閫夋嫨鏃犳剰涔夌殑鍙嶅悜鍜岃繛缁紓绉伙紝鏂板鍔ㄤ綔缁勬帰绱㈡潈閲嶏細

```text
accelerate       50%
turn_left        10%
turn_right       10%
drift_left       10%
drift_right      10%
reverse          10%
```

鍚屼竴鍔ㄤ綔缁勭殑涓変釜鎸佺画鏃堕棿鏉冮噸鐩稿悓銆俻restart action mask 浼氬厛杩囨护涓嶅彲鐢ㄥ姩浣滐紝鍐嶅鍓╀綑鏉冮噸褰掍竴鍖栵紱杩涘叆 `lap=0` 鍚庢仮澶嶅畬鏁村垎甯冦€傝绛栫暐鍙綔鐢ㄤ簬璁粌鎺㈢储锛実reedy 璇勪及涓嶅彈褰卞搷銆?

鏃堕棿鎯╃綒宸蹭粠 `-0.05 / 绉抈 鎻愰珮鍒?`-0.25 / 绉抈锛屽己搴︿负鍘熸潵鐨?5 鍊嶏紱杩欎細闄嶄綆鍘熷湴绛夊緟鍜屾棤鏁堢巼鍔ㄤ綔鐨勯暱鏈熷洖鎶ャ€?

### 鏈€鏂?000姝ヨ瘖鏂?

璁粌鏃ュ織 `train_20261126_232853.jsonl`锛?

- 1000姝ワ紝epsilon 浠?.999闄嶅埌0.2锛屽钩鍧囩害0.52锛?
- 鍔ㄤ綔鍒嗗竷涓?accelerate 219銆乨rift_left 207銆乨rift_right 195銆乼urn_left 145銆乼urn_right 135銆乺everse 99锛?
- 涓や釜 episode 閮藉湪 time limit 鎴柇锛宺eward 鍒嗗埆绾?-955.9 鍜?-824.6锛宍wall` 涓?`backwards` 鏄富瑕佽礋椤广€?

璇勪及鏃ュ織 `evaluate_20261126_233748.jsonl`锛?

- greedy 璇勪及涓彧鏈?accelerate 48 娆°€乼urn_left 3 娆★紱
- 绗?姝ュ悗澶氭鍑虹幇 `isGoingBackwards=16`锛屽埌绗?1姝ョ疮璁?reward 绾?-195.7锛屼粛鏈€氳繃 prestart銆?

杩欒鏄庤瘎浼伴樁娈靛凡缁忓畬鍏ㄧ粫杩?epsilon锛岄棶棰樹笉鏄€滈殢鏈烘帰绱㈠お澶氣€濓紝鑰屾槸褰撳墠 Q 缃戠粶宸茬粡褰㈡垚浜嗛敊璇瓥鐣ャ€傚姞鏉冩帰绱㈢敤浜庝笅涓€杞缁冩敼鍠勯殢鏈烘牱鏈紝涓嶅簲鎶婂綋鍓嶅潖 checkpoint 缁х画褰撲綔鍙潬璧风偣銆?

璺緞妫€鏌ュ彂鐜帮細2026-11-27 08:59 鐨勫姞鏉冩帰绱㈣缁冧繚瀛樺湪 `checkpoints/weighted_exploration/dqn_latest.pt`锛屼絾 09:00 鐨勮瘎浼板姞杞界殑鏄棫鐨?`checkpoints/dqn_latest.pt`銆備袱娆℃枃浠剁殑鍝堝笇涓嶅悓锛屽洜姝よ璇勪及涓嶆槸鏈€鏂拌缁冪殑鐩存帴缁撴灉銆傚悗缁瘎浼板繀椤讳娇鐢ㄨ缁冨懡浠や腑鍚屼竴涓?`--save-dir` 涓嬬殑 checkpoint銆?

### PPO 鐙珛鐗堟湰

鏂板鐙珛 PPO 瀹炵幇锛屼笉淇敼 DQN 鐨?checkpoint 鏍煎紡锛?

- `ppo_agent.py`锛欳NN actor-critic銆乵asked Categorical policy銆丟AE銆丳PO clipped objective銆乿alue loss 鍜?entropy regularization锛?
- `train_ppo.py`锛?28-step rollout銆佸 epoch 鏇存柊銆丣SONL 鏃ュ織鍜岀嫭绔?checkpoint锛?
- `evaluate_ppo.py`锛氱‘瀹氭€х殑 PPO policy 璇勪及锛?
- actor 鍒濆 bias 浣跨敤 50% accelerate銆?0% turn銆?0% drift銆?0% reverse 鐨勫厛楠岋紱
- checkpoint 榛樿淇濆瓨鍦?`ReinforceLearning/checkpoints/ppo/ppo_latest.pt`锛?
- `ppo_test.py` 宸插湪 CPU 涓婂畬鎴愪竴娆″墠鍚戙€侀噰鏍枫€丟AE銆佸弬鏁版洿鏂板拰 checkpoint I/O smoke test銆?

### PPO 棣栨600姝ヨ瘖鏂?

`ppo_train_20261127_090514.jsonl` 鐨勮瘖鏂樉绀猴細

- 绗竴姝ュ己鍒?`accelerate/0.6s` 鍚?`speed=-240`銆乣direction_forward=False`锛岃鏄?reset 鎺ュ彈浜嗕竴涓湭鎭㈠鎴愰潤姝㈣捣鐐圭殑鐘舵€侊紱
- 璇ュ紓甯?episode 鐨勫墠鍗婃鎸佺画浜х敓 `backwards` 鍜?`wall` 澶х綒锛?
- 闅忓悗 PPO 鐨?entropy 蹇€熶粠绾?.57闄嶅埌绾?.13锛岀瓥鐣ュ缂╁埌 `drift_left`锛屽叡鍑虹幇433娆★紱
- 鍥犳杩欐璁粌鐨勫乏 drift 涓嶈兘鍙В閲婁负绛栫暐閫夋嫨锛岃捣鐐圭姸鎬侀敊璇篃姹℃煋浜嗚缁冩暟鎹€?

鐜宸插鍔?prestart 鏍￠獙锛氬彧瑕?`abs(speed)>=100` 鎴?`time>500`锛屽氨鍒ゅ畾 state 鍔犺浇澶辫触骞堕噸璇曪紝涓嶅啀鎶婂€掕溅涓殑鐘舵€佸綋浣滃悎娉曡捣鐐广€?

### 閫熷害姝ｅ鍔遍檷浣?

姝ｅ父鏂瑰悜閫熷害濂栧姳浠?`+0.1` 闄嶄负 `+0.02`锛?鍊嶉檷浣庯級锛涢敊璇柟鍚戦€熷害鎯╃綒浠嶄繚鎸?`-0.5`锛屼笉闅忔湰娆¤皟鏁撮檷浣庛€傛椂闂存儵缃氫粛涓?`-0.25 / 绉抈銆?

### 閫熷害濂栧姳鍜岄暱鏈熸棤杩涘睍鎯╃綒鏇存柊

閫熷害濂栧姳鐜板湪鍙锛?

```text
isGoingBackwards == 8
涓?signed speed >= 300
```

鍙戞斁 `+0.02 脳 normalized_speed 脳 seconds`銆傚叾浣欐柟鍚戞垨浣庨€熸儏鍐典娇鐢?`-2.5 脳 normalized_speed 脳 seconds` 鐨勫ぇ缃氶」銆?

鏂板浜嬩欢鍨?`no_progress`锛氬湪鏈夋晥姣旇禌鐘舵€佷笅杩炵画20绉掓病鏈夋甯告柟鍚戠殑鏂?checkpoint 杩涘害鏃舵墸 `-10.0`锛岄殢鍚庨噸鏂拌鏃讹紱楂橀€熺粫鍦堜篃浼氬彈鍒拌鎯╃綒銆?

纰版挒鍗虫椂缃?`wall` 宸蹭粠 `-10.0` 闄嶄负 `0.0`锛屽嵆鍒犻櫎鍗虫椂纰版挒 reward 鎯╃綒锛涚鎾炵粺璁″拰杩炵画7娆＄鎾炵殑 earlyStop 浠嶄繚鐣欍€?

閫嗗悜缃?`backwards` 宸蹭粠 `-2.5 / 绉抈 鎻愰珮鍒?`-25.0 / 绉抈锛屽嵆鍘熸潵鐨?0鍊嶏紱`0/8` 姝ｅ父鏂瑰悜鐨勫垽瀹氫笉鍙樸€?

### 鎸佺画鏃堕棿鏀逛负 1/2/3 鎸′綅

绛栫暐浠嶇劧杈撳嚭18涓鏁ｅ姩浣滐紝浣嗘瘡涓姩浣滅粍鍚堢幇鍦ㄤ娇鐢ㄤ笁涓寔缁椂闂存尅浣嶏細

```text
accelerate/reverse: 0.5 + 鎸′綅*0.15 = 0.65 / 0.80 / 0.95 绉?
turn_left/turn_right: 0.3 + 鎸′綅*0.10 = 0.40 / 0.50 / 0.60 绉?
drift_left/drift_right: 鏆傛寜杞悜鍏紡澶勭悊 = 0.40 / 0.50 / 0.60 绉?
```

寮哄埗棣栧姩浣滄敼涓?`accelerate / 鎸′綅1`锛屽疄闄呮寔缁椂闂翠负0.65绉掋€傛棩蹇楁柊澧?`duration_level`锛屾棫鍩轰簬0.2/0.4/0.5鐨?checkpoint 涓嶅啀涓庡綋鍓嶆寔缁椂闂磋涔夊吋瀹广€?

### PPO 缁鍒?000姝ョ殑鍊掕溅璇婃柇

`ppo_train_20261127_093835.jsonl` 浠?`ppo_clean2/ppo_latest.pt` 鐨?000姝ョ画璁埌4000姝ャ€傜画璁鍔ㄤ綔缁熻锛?

```text
reverse      963
turn_left    721
turn_right   614
accelerate   269
drift_left   248
drift_right  185
```

`reverse` 鐨勫師濮?reward 骞冲潎绾?`-2.33`锛?63娆′腑鏈?93娆￠€熷害涓鸿礋銆?15娆℃柟鍚戦敊璇紱鍚?episode 鐨?`backwards` 鍜?`no_progress` 涔熼兘鏄緢澶х殑璐熼」銆傚洜姝ゅ€掕溅涓嶆槸琚鍔卞嚱鏁扮洿鎺ュ鍔憋紝鑰屾槸绛栫暐鍦ㄥ潖鏂瑰悜鍜岀鎾炲悗鐨勬湰鍦版仮澶嶇姸鎬佷腑褰㈡垚浜嗗眬閮ㄦ渶浼樸€傚悗缁€冭檻鎶?reverse 闄愬埗鍦ㄤ綆閫?鍗′綇鎭㈠绐楀彛锛岃€屼笉鏄棤鏉′欢鍏佽銆?

### Reference reward 妯″紡

榛樿 `REWARD_MODE` 宸插垏鎹负 `reference`锛?

- checkpoint 濂栧姳鎸?`floor(8700 / ((lapsize/4)*3))` 鍔ㄦ€佽绠楋紱
- wall 鍗虫椂 reward 褰撳墠涓?`0`锛汻eference 鐨?hit 鏉′欢浠嶇敤浜庣鎾炵粺璁″拰 earlyStop锛?
- terrain 姣忚法杩?0涓父鎴忔椂闂村崟浣嶈Е鍙?`-15`锛?
- backwards 姣忚法杩?0涓父鎴忔椂闂村崟浣嶄笖 `isGoingBackwards>15` 瑙﹀彂 `-2`锛?
- time 鍦?`race_state=115` 涓旇法杩?0涓父鎴忔椂闂村崟浣嶆椂瑙﹀彂 `-1`锛岄€熷害>1080鏃朵负 `-0.5`锛?
- 杩炵画7娆?wall hit 浼氭彁鍓嶇粨鏉?episode銆?

鍘熸潵鐨勮嚜瀹氫箟 reward 浠嶄繚鐣欏湪浠ｇ爜涓紝浣?reference 妯″紡涓?speed銆乶o_progress銆乺epeat銆乴ow_speed 绛夐澶栭」涓?銆傚悎鎴愮姸鎬佹祴璇曞凡楠岃瘉 checkpoint銆乼imer銆亀all 鍜?backwards 浜嬩欢銆?

### PPO Reference 1000 姝ュ缂╁埌 accelerate

鏈€鏂?`ppo_train_20261127_112042.jsonl` 鐨勮缁冨姩浣滀粛鏈夎浆鍚戝拰 drift锛?

```text
accelerate 387
turn_right 193
drift_left 151
turn_left 133
drift_right 106
reverse 30
```

浣嗙‘瀹氭€ц瘎浼?`ppo_evaluate_20261127_113808.jsonl` 涓?`accelerate=49/49`銆傝瘎浼拌建杩圭3姝ユ嬁鍒颁竴娆?checkpoint `+280`锛屼箣鍚?`lap=0, cp=0` 涓€鐩翠笉鎺ㄨ繘锛屾寔缁彈鍒?`terrain=-15` 鍜?`wall=-10` 绛変簨浠剁綒銆傝缁冧粛鏈夊姩浣滄帰绱紝浣?greedy policy 宸茬粡閫夋嫨浜嗕竴涓€滃悜鍓嶅姞閫熶絾涓嶆帹杩涒€濈殑瀹夊叏鍔ㄤ綔銆?

杩欒鏄?Reference reward 鏈韩娌℃湁璁＄畻閿欒锛涗笅涓€姝ュ簲鍏堢敤鍥哄畾杞悜 baseline 鎴?curriculum 楠岃瘉閬撹矾鏂瑰悜锛岃€屼笉鏄彧缁х画澧炲姞璁粌姝ユ暟銆?

### 鏂板 Teacher Demonstration / Behavior Cloning

鏂板 `demonstration.py`锛?

- `record` 璇诲彇鐪熷疄 Windows 閿洏鐘舵€佸拰 mGBA 鐢婚潰锛屼笉娉ㄥ叆鍔ㄤ綔锛?
- `train` 鐢ㄥ弻澶翠氦鍙夌喌璁粌 PPO actor锛? 绫诲姩浣滅粍鍚?+ 3 绫绘寔缁椂闂达紝骞堕粯璁や娇鐢ㄩ€嗛鐜?class weights 闄嶄綆 accelerate/level1 鍋忕疆锛?
- 鏀寔褰撳墠 1/2/3 鎸佺画鏃堕棿鎸′綅锛屽苟鏍规嵁 teacher 杩炵画鎸変綇鍔ㄤ綔鐨勬椂闂撮€夋嫨鏈€鎺ヨ繎鎸′綅锛?
- 褰曞埗鎸夐敭涓?X銆佹柟鍚戦敭銆丼锛圙BA R锛夈€乑锛圙BA B锛夛紝Q 鍋滄褰曞埗锛?
- CPU 鍚堟垚鏁版嵁宸查€氳繃 behavior-cloning銆乧heckpoint 淇濆瓨鍜?`PPOAgent.load_policy` smoke test銆?

鏃х殑 flat-18 BC checkpoint 涓庢柊鍙屽ご actor 涓嶅吋瀹癸紝闇€瑕佺敤鍚屼竴涓?`teacher.npz` 閲嶆柊璁粌 BC銆?

鍙﹀鍙戠幇骞朵慨澶嶄簡绀烘暀 observation 棰勫鐞嗕笉涓€鑷达細鏃?`demonstration.py` 淇濆瓨鍘熷鍗曞抚锛岃€岀幆澧?`step()` 浣跨敤 `max_frames(previous, current)`銆傜幇鍦ㄥ綍鍒惰剼鏈凡鏀逛负鐩稿悓鐨?max-frame observation锛涗慨澶嶅墠鐢熸垚鐨?`teacher.npz` 闇€瑕侀噸鏂板綍鍒讹紝鍚﹀垯 BC 璁粌杈撳叆涓庨棴鐜瘎浼拌緭鍏ュ垎甯冧笉鍚屻€?

### BC 闂幆鎾炲璇婃柇

浣跨敤淇鍚庣殑 `teacher_maxframe.npz` 閲嶆柊璁粌寰楀埌 `bc_initial_split_v2.pt`銆傛渶鏂拌瘎浼颁腑鍔ㄤ綔鍒嗗竷涓猴細

```text
accelerate 22
turn_left  11
turn_right  8
```

鍙宠浆骞朵笉鏄殢鏈烘秷澶辨垨鍑┖浜х敓锛涙暀甯堟暟鎹腑浠嶆湁76涓猺ight鏍锋湰銆傞棶棰樻槸 BC 鍦ㄧ绾跨ず鏁欏抚涓婂噯纭巼寰堥珮锛屼絾闂幆鏃朵細鍥犱负涓€娆¤交寰亸宸繘鍏ユ暀甯堟病鏈夎鐩栫殑瑙嗚鐘舵€侊紝闅忓悗杩炵画璇垽骞舵挒澧欍€傝繖鏄?behavior cloning 鐨?covariate shift/compounding error锛屼笉鏄崟绾姩浣滃垎绫诲ご閿欒銆?

鍚庣画闇€瑕?DAgger 鎴栨寜 PPO 鍐崇瓥杈圭晫褰曞埗绾犻敊鏁版嵁锛涚户缁彧鐢ㄧ绾?teacher.npz 璁粌锛岄棴鐜〃鐜颁笉浼氳嚜鍔ㄦ帴杩戞暀甯堛€?

### DAgger 鑴氭湰涓庢ā鍨嬫竻鐞?

鏂板 `dagger.py`锛歴tudent 浠?PPO/BC checkpoint 椹鹃┒锛宼eacher 鎸夐敭鎺ョ涓嬩竴涓喅绛栵紝骞惰褰?`teacher_mask`銆俙demonstration.py train` 浼氳繃婊?DAgger 鏂囦欢涓殑 student 鑷富鏍锋湰锛屽彧浣跨敤 teacher 绾犳鏍锋湰銆?

宸插垹闄?`ReinforceLearning/checkpoints` 涓嬫墍鏈?`.pt/.pth` 鏃фā鍨嬫枃浠讹紱`mgba_start.state/json`銆佹棩蹇楀拰 `teacher_*.npz` 绀烘暀鏁版嵁淇濈暀銆傚綋鍓嶉渶瑕佸厛鐢ㄦ暀甯堟暟鎹噸寤?`bc_dagger_init.pt`锛屽啀杩涜 DAgger 閲囬泦銆?

DAgger 宸插鍔犲悗鍙伴敭鐩樼洃鎺э細teacher 鍦?student 鍔ㄤ綔鎸佺画鏈熼棿鎸変笅鐨勭籂閿欓敭涔熶細淇濈暀涓轰笅涓€鍐崇瓥鐨?pending correction锛屼笉浼氬洜杞鏃跺簭鑰屼涪澶便€傝捣璺戝墠琚?action mask 绂佹鐨?reverse/drift 浠嶄笉浼氭帴绠°€?

鍚屾椂绉婚櫎浜?`automatic.press_buttons()` 涓瘡涓姩浣滈噸澶嶆墽琛?`_focus_mgba()` 鐨勮涓恒€傜幇鍦ㄧ幆澧冨彧鍦?reset 鏃惰仛鐒︿竴娆?mGBA锛岄伩鍏?student 鎸佺画鎶㈠崰鍓嶅彴绐楀彛鍜岄紶鏍囩劍鐐广€?

褰曞埗 teacher demonstration锛?

```powershell
python demonstration.py record --output E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\demonstrations\teacher.npz
```

鎸夐敭鏄犲皠锛?

```text
X                         accelerate
X + Left/Right            turn_left/turn_right
X + S + Left/Right        drift_left/drift_right
Down + Z                  reverse
Q                         stop recording
```

璁粌 behavior-cloning student锛?

```powershell
python demonstration.py train --data E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\demonstrations\teacher.npz --output E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\ppo_bc\bc_initial.pt --epochs 20 --device cuda
```

浠?student baseline 鍒濆鍖?PPO锛?

```powershell
python train_ppo.py --bc-init E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\ppo_bc\bc_initial.pt --timesteps 1000 --learning-rate 0.00005 --entropy-coef 0.01 --clip-ratio 0.1 --save-dir E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\ppo_bc_rl --device cuda
```

`--bc-init` 鍙姞杞?teacher 鐨?actor 缃戠粶锛屼笉缁ф壙鏃?optimizer锛涘洜姝よ繖鐩稿綋浜庡湪 behavior-cloning baseline 涓婅繘琛岃交寰?PPO 寰皟銆傝娴佺▼涓嶄細鑷姩鍙戦€佹暀甯堝姩浣滐紱褰曞埗鏃跺彧璇诲彇 mGBA 绐楀彛涓殑鐪熷疄閿洏杈撳叆鍜屽綋鍓嶇敾闈€?

### 鏂规 A锛氬浐瀹氬抚鍚庣

鏂板 `fixed_mgba_env.py`锛屼娇鐢?mGBA Lua 鐨?`setKeys + runFrame` 鏇夸唬 SendInput + sleep锛沗train_ppo.py` 鍜?`evaluate_ppo.py` 榛樿浣跨敤 `--backend fixedmgba`锛屾棫 mGBA 浠嶅彲鐢?`--backend mgba` 瀵圭収銆?

`state_reader.lua` 鐨?Lua bridge 宸插鍔?`STEP <request> <keymask> <frames>` 鍛戒护锛屽苟閲嶆柊鐢熸垚鑴氭湰锛沗fixed_mgba_test.py` 鐢ㄤ簬楠岃瘉鍥哄畾甯у姞閫熴€侀仴娴嬪拰 observation銆?

鍙﹀淇濈暀 `retro_env.py` 鍜?`retro_test.py` 浣滀负 Stable-Retro 鍙€夊悗绔紱鍦?`Reference/MarioKartSuperCircuit-GbAdvance` 涓ˉ榻愪簡 `metadata.json`銆乣rom.sha`銆乣rom.gba` 鍜屾牴鐩綍 state锛屽苟灏?scenario 鎸囧悜瀹為檯瀛樺湪鐨?`script_race.lua`銆係table-Retro Windows 婧愮爜鏋勫缓宸插仠姝紝褰撳墠涓嶄綔涓洪粯璁よ矾寰勩€?

#### 鏂规 A 鐪熷疄鑱旇皟璁板綍锛?026-11-27锛?

- 褰撳墠 mGBA 涓?`0.10.5`锛岄珮浜庝慨澶嶉樆濉炲紡 `runFrame()` 闂鐨?`0.10.2`銆?
- 鏈€鍒濅粠 `frame` 鍥炶皟鍐呴儴寰幆璋冪敤 `runFrame()` 浼氶樆濉烇紝鏂规宸叉敼涓虹湡瀹炶緭鍏ュ抚鍗忚銆?
- 鑱旇皟鏃跺彂鐜板苟淇鍗忚鍙傛暟椤哄簭閿欒锛歅ython 鍙戦€?`STEP <keymask> <frames> <request_id>`锛孡ua 鐜板湪鎸夊悓涓€椤哄簭瑙ｆ瀽銆?
- 褰撳墠 Lua 鍦?`keysRead` 鍥炶皟涓缃寜閿紝杈撳叆鎶曢€掍笉渚濊禆榧犳爣銆侀敭鐩樻敞鍏ユ垨绐楀彛鑱氱劍銆?
- `python fixed_mgba_test.py --steps 5 --action 0` 宸查€氳繃锛? 娆?`accelerate` 鍔ㄤ綔鍧囨甯哥粨鏉燂紝閫熷害 `170 鈫?526 鈫?776 鈫?806`锛岀 4 姝ヨ法绾垮苟寰楀埌 checkpoint 濂栧姳 `+320`銆?
- `python train_ppo.py --backend fixedmgba --bc-init .../bc_dagger_v1.pt --timesteps 64 --rollout-steps 64 --checkpoint-interval 64 --save-dir .../ppo_fixedmgba_smoke --device cuda` 宸查€氳繃锛氬畬鎴?64 涓浐瀹氬抚鍔ㄤ綔銆佷竴娆?PPO 鏇存柊骞朵繚瀛?checkpoint锛涜繍琛岄€熺巼绾?`0.85鈥?.39 loop/s`銆?
- `python evaluate_ppo.py --backend fixedmgba --checkpoint .../ppo_fixedmgba_smoke/ppo_latest.pt --episodes 1 --max-steps 10 --device cuda` 宸查€氳繃锛?0 姝ヨ瘎浼板畬鎴愶紝鍔ㄤ綔缁熻涓?`accelerate=8, reverse=2`锛岀疮璁?reward `190`锛屾棩蹇楀凡鍐欏叆 `ReinforceLearning/log/ppo_evaluate_20261127_145801.jsonl`銆?
- 鏂规 A 鐨勫浐瀹氬抚 smoke test銆丳PO 鏇存柊鍜?PPO 璇勪及鍧囧凡瀹為檯閫氳繃銆係table-Retro 浠嶆湭瀹夎锛屼笉浣滀负榛樿鍚庣銆?

#### 纰版挒濂栧姳鏈€缁堝皬骞呮仮澶嶏紙2026-11-27锛?

- `REFERENCE_REWARD["wall"]` 鍜屽吋瀹归厤缃?`REWARD_WEIGHTS["wall"]` 鏈€缁堢‘瀹氫负 `-0.5`銆?
- 褰撳墠姣忎釜鏂扮殑纰版挒涓婂崌娌挎墸 `-0.5`锛沗hit` 浠嶇敤浜庣鎾炵粺璁°€佹棩蹇楀拰杩炵画 7 娆＄鎾炲悗鐨?earlyStop銆?
- 鎸佺画鎺ヨЕ涓嶄細閫愬抚瑙﹀彂浜嬩欢锛岄噸鏂版澗寮€鍚庡啀娆″彂鐢?`闈?鈫?` 鎵嶈褰曚负鏂扮鎾炪€?

#### PPO 杞悜鎺㈢储涓庡姩浣滃巻鍙诧紙2026-11-27锛?

- 灏嗙粍鍚堝姩浣滃厛楠岃皟鏁翠负 `accelerate=0.50, turn_left=0.20, turn_right=0.10, drift_left=0.10, drift_right=0.05, reverse=0.05`锛屾瘡涓粍鍚堢殑涓変釜鎸佺画鏃堕棿妗ｄ綅绛夋鐜囥€?
- actor 鏂板 18 缁翠笂涓€鍔ㄤ綔 one-hot 杈撳叆锛歚CNN(image) -> cat(features, previous_action) -> shared MLP`銆?
- PPO rollout buffer銆佸弬鏁版洿鏂般€佺‘瀹氭€ц瘎浼板拰 DAgger 鍧囦繚瀛?浼犻€掑姩浣滃巻鍙层€?
- 澧炲姞纭€у乏鍙充簰鏂ユ帺鐮侊細宸﹁浆鎴栧乏婕傜Щ鍚庣殑涓嬩竴鍐崇瓥涓嶈兘鍙宠浆鎴栧彸婕傜Щ锛涘彸渚у悓鐞嗐€備綔鐢ㄦ槸娑堥櫎宸﹀彸鍔ㄤ綔涓€姝ヤ竴鎹㈢殑闇囪崱銆?
- 鏂板 checkpoint v2锛涙棫 image-only checkpoint 浼氭妸鏂板鍘嗗彶杈撳叆鏉冮噸琛ラ浂鍚庡姞杞姐€傛棫 checkpoint 鍗囩骇鍜?BC 鍒濆鍖栨椂 actor 浼氭寜鏂板厛楠岄噸鏂板垵濮嬪寲锛屼箣鍚庤缁冨彲缁х画瀛︿範鐘舵€佺浉鍏虫鐜囥€?
- 楠岃瘉閫氳繃锛歚ppo_test.py`銆佸疄闄?64 姝ユ棫 checkpoint 鍗囩骇銆? epoch BC fixed-frame 杈撳叆 smoke test銆佸叏閮ㄧ浉鍏虫枃浠?`py_compile`銆?

#### 杩炵画鍚屾柟鍚戣涓烘儵缃氾紙2026-11-27锛?

- 淇浜?Reference 妯″紡姝ゅ墠娌℃湁鎺ュ叆 `repeat_action` 鐨勯棶棰樸€?
- `turn_left`/`drift_left` 杩炵画閫夋嫨锛屾垨 `turn_right`/`drift_right` 杩炵画閫夋嫨鏃讹紝姣忎釜鍚庣画鍐崇瓥鎵?`-100.0`銆?
- 鍔犻€熸垨鍊掕溅浼氶噸缃繛缁柟鍚戯紝鍥犳姝ｅ父鐩寸嚎琛岄┒涓嶅彈缃氾紱宸﹀彸鏂瑰悜涔嬮棿鐨勭‖鎬т簰鏂ユ帺鐮佺户缁敓鏁堛€?
- fixed-mGBA銆佹棫 mGBA 鍜?Retro 涓変釜鐜鍧囧凡鎺ュ叆 `repeat_action`锛屾棩蹇椾腑鐨?`components.repeat_action` 鍙洿鎺ユ牳鏌ャ€?

#### 鍥哄畾杞悜鎸佺画鏃堕棿锛?026-11-27锛?

- 鏈夋晥鍔ㄤ綔鐢?18 涓缉鍑忎负 10 涓細accelerate/reverse 鍚勪繚鐣?3 涓寔缁椂闂达紝鍥涚 turn/drift 鍙繚鐣欏浐瀹?`0.5 s`銆?
- 鏈夋晥绱㈠紩涓?`0,1,2,4,7,9,10,11,13,16`锛涘叾涓?`4/7/13/16` 鍒嗗埆瀵瑰簲宸﹁浆銆佸彸杞€佸乏婕傜Щ銆佸彸婕傜Щ鐨勫浐瀹?0.5 绉掋€?
- fixed-mGBA銆佹棫 mGBA銆丷etro銆丳PO 璁粌/璇勪及鍜?DQN 鎺㈢储鏉冮噸鍏ㄩ儴浣跨敤璇ユ湁鏁堟帺鐮併€?
- 鍔ㄤ綔鍏堥獙鍦ㄦ帺鐮佸悗浠嶆弧瓒?`accelerate=0.5, turn_left=0.2, turn_right=0.1, drift_left=0.1, drift_right=0.05, reverse=0.05`銆?
- `ppo_test.py` 鍜屽姩浣滆В鐮?smoke test 宸查€氳繃銆?

#### 鍙嶅悜鎯╃綒鎻愰珮锛?026-11-27锛?

- Reference 鍙嶅悜浜嬩欢鐢?`-2.0` 鎻愰珮涓?`-10.0`銆?
- 瑙﹀彂鏉′欢淇涓衡€渀isGoingBackwards > 15` 鎴?signed speed < 0鈥濓紝涓旀父鎴忓唴 `time` 璺ㄨ秺 10 鍗曚綅銆?
- 淇浜嗛儴鍒嗗€掕溅姝ラ `isGoingBackwards` 浠嶄负 0/8銆佷絾瀹為檯閫熷害涓?`-240/-256` 鏃舵病鏈夊弽鍚戞儵缃氱殑婕忔礊銆?

#### 绂佺敤婕傜Щ鍔ㄤ綔锛?026-11-27锛?

- 鏈夋晥鍔ㄤ綔绌洪棿浠?10 涓繘涓€姝ョ缉鍑忎负 8 涓紝鍙繚鐣?accelerate銆乼urn_left銆乼urn_right銆乺everse銆?
- 鏈夋晥绱㈠紩涓?`0,1,2,4,7,9,10,11`锛沗turn_left` 鍜?`turn_right` 鍥哄畾 `0.5 s`锛宎ccelerate/reverse 淇濇寔涓夋。鎸佺画鏃堕棿銆?
- fixed-mGBA銆佹棫 mGBA銆丷etro銆丳PO 璁粌/璇勪及涓?DQN 鎺㈢储鍒嗗竷鍧囩姝?drift銆?
- checkpoint 鍗囩骇涓?v4锛涘姞杞?v3 鍙婃洿鏃?checkpoint 鏃朵細淇濈暀瑙嗚涓诲共鍜?critic锛屼絾 actor 鎸夋棤 drift 鐨?8 鍔ㄤ綔鍏堥獙閲嶆柊鍒濆鍖栥€?

#### 鍚屾柟鍚戞儵缃氬闄愶紙2026-11-27锛?

- 淇濈暀 `repeat_action=-100`锛屼絾浠庘€滅浜屾绔嬪嵆澶勭綒鈥濊皟鏁翠负鈥滆繛缁悓鏂瑰悜绗?3 娆″紑濮嬪缃氣€濄€?
- 鍚屾柟鍚戠 1銆? 娆″潎涓嶇綒锛涚 3 娆″強浠ュ悗姣忎釜鍐崇瓥鎵?`-100`銆?
- 鍔犻€熸垨鍊掕溅浼氭妸杩炵画璁℃暟娓呴浂锛涘垏鎹㈠埌鍙嶆柟鍚戞椂浠庢柊鏂瑰悜鐨勭 1 娆￠噸鏂拌鏁般€?

#### 绂佺敤鍊掕溅鍔ㄤ綔锛?026-11-27锛?

- 鏈夋晥鍔ㄤ綔绌洪棿浠?8 涓缉鍑忎负 5 涓紝鍙繚鐣?accelerate銆乼urn_left銆乼urn_right銆?
- 鏈夋晥绱㈠紩涓?`0,1,2,4,7`锛涘乏鍙宠浆鍥哄畾 `0.5 s`锛屽姞閫熶繚鐣?`0.65/0.8/0.95 s`銆?
- reverse 鍜?drift 鍧囪 action mask 姘镐箙绂佹锛沜heckpoint 鍗囩骇涓?v5锛屾棫 checkpoint 棣栨缁鏃?actor 鎸夋柊鐨?5 鍔ㄤ綔鍏堥獙閲嶆柊鍒濆鍖栥€?

#### 涓夊姩浣滃浐瀹氭椂闀夸笌姒傜巼涓婇檺锛?026-11-27锛?

- 鏈夋晥鍔ㄤ綔浠?5 涓缉鍑忎负 3 涓細accelerate 鍥哄畾 `0.8 s`锛宼urn_left/turn_right 鍥哄畾 `0.5 s`銆?
- 鏈夋晥绱㈠紩涓?`1,4,7`锛沗reverse`銆乣drift_left`銆乣drift_right` 鍏ㄩ儴绂佺敤銆?
- 涓変釜鍔ㄤ綔鐨勫垵濮嬫鐜囨渶缁堣皟鏁翠负 `accelerate=0.60, turn_left=0.25, turn_right=0.15`锛屾€诲拰涓?1銆?
- 姣忎釜鍚堟硶鍔ㄤ綔鐨勬渶缁堢瓥鐣ユ鐜囩‖鎬ч檺鍒跺湪 `[0.20, 0.60]`锛涗笂涓嬮檺鍦?softmax 鎺╃爜鍚庢墽琛岋紝骞跺悓鏃剁敤浜庨噰鏍峰拰 PPO 鏇存柊銆?
- checkpoint 鍗囩骇涓?v7锛涘姞杞芥洿鏃?checkpoint 鏃朵繚鐣欒瑙変富骞插拰 critic锛屼絾 actor 鎸変笁鍔ㄤ綔鍏堥獙閲嶆柊鍒濆鍖栥€?

#### 杞悜鍚庡己鍒跺姞閫燂紙2026-11-27锛?

- 涓鸿В鍐抽珮棰?checkpoint 濂栧姳瀵艰嚧鈥滆浆寮悗缁х画杞集鈥濈殑鍔ㄤ綔鑷浉鍏筹紝鏂板杞悜涓婇檺銆?
- 浠绘剰涓€娆¤浆鍚戝悗鐨勪笅涓€姝ラ兘鍙兘鏄?accelerate锛涙墽琛屽姞閫熷悗鎵嶉噸鏂板紑鏀句簲涓姩浣溿€?
- 璇ヨ鍒欑洿鎺ヤ綔鐢ㄤ簬 action mask锛屼笉渚濊禆 `repeat_action` 鏁板€煎ぇ灏忥紝骞跺悓鏃剁敤浜庤缁冦€佽瘎浼板拰 DAgger銆?
- 璇ョ‖瑙勫垯浼氶樆姝㈣繛缁浆鍚戯紝鍥犳鎬ュ集鎴栨帀澶村繀椤婚€氳繃鈥滆浆鍚?鈫?鍔犻€?鈫?杞悜鈥濋€愭瀹屾垚銆?

#### 璧疯窇鍚庣珛鍗冲紑鏀惧叏閮ㄥ姩浣滐紙2026-11-27锛?

- 淇浜?`lap=2005` 鎸佺画瀛樺湪鏃讹紝姒傜巼鏃ュ織闀挎湡鍙樉绀?3 涓姩浣滅殑闂銆?
- 姣忚疆 reset 鍚庣涓€姝ヤ粛寮哄埗涓斿彧鍏佽 `accelerate`銆?
- 绗竴姝ユ墽琛屽悗绔嬪嵆寮€鏀惧叏閮?5 涓姩浣滐紝`prestart` 閬ユ祴涓嶅啀闀挎湡灞忚斀鍊掕溅鍙嶆墦鍔ㄤ綔銆?

#### 鍧忚捣姝ヤ笌鎸佺画鍙嶅悜鏃╁仠锛?026-11-27锛?

- 寮哄埗璧疯窇鍔ㄤ綔鍚庯紝濡傛灉 signed speed 浣庝簬 100 鎴栨柟鍚戞湭鍚戝墠锛岀珛鍗虫埅鏂?episode锛宺eason=`launch_failed`銆?
- 浠绘剰杩炵画 20 涓喅绛?`direction_forward=False` 鏃剁珛鍗虫埅鏂紝reason=`too_many_backwards_decisions`銆?
- 鏃╁仠鍚庢甯?reset锛岄伩鍏嶄竴娆″潖璧锋鎴栧崱澧欎骇鐢熸暟鐧句釜鐩稿悓鐨?`-25` 鏍锋湰銆?

#### Checkpoint 璇剧▼璁粌锛?026-11-27锛?

- PPO 璁粌鍜岃瘎浼版柊澧?`--target-cp`锛岄粯璁ょ涓€闃舵鐩爣涓?`progress>=4`锛堢涓€涓疄闄?checkpoint `cp=4`锛夈€?
- 鍒拌揪鐩爣鏃?episode 鎴愬姛缁堟锛宺eason=`target_cp_reached`锛屽苟棰濆鑾峰緱 `+20` 鐩爣濂栧姳銆?
- 璁粌涓畬鎴愮洰鏍囧悗鑷姩鍓嶈繘鍒颁笅涓€涓?checkpoint锛坄4 鈫?8 鈫?12鈥锛夛紝涓嶉渶瑕侀噸鍚€?
- 鏅嬬骇鏉′欢鏀逛负鍚屼竴鐩爣杩炵画鎴愬姛 3 娆★紝閬垮厤涓€娆′茎骞搁€氳繃灏辫繃鏃╂彁楂橀毦搴︺€?
- 浠讳綍澶辫触閮戒細娓呴浂杩炵画鎴愬姛娆℃暟銆?
- 姣忔鍒拌揪鐩爣閮戒細鍘熷瓙瑕嗙洊 `ppo_latest.pt`锛涚洰鏍囨檵绾ф垨鍥為€€鏃跺悓鏍峰彧鏇存柊璇ユ枃浠躲€?
- 淇 PPO rollout 杈圭晫锛歵erminated 鍜?truncated 鍧囩粓姝?GAE 鐨勮法 episode 閫掓帹锛屽け璐?episode 鐨勬牱鏈粛姝ｅ父鍙備笌鍙傛暟鏇存柊銆?
- 鏂板鑷€傚簲鐩爣鍥為€€锛氬鏋?episode 杩炰笂涓€ checkpoint 閮芥病杈惧埌锛岀珛鍗冲洖閫€涓€绾э紱濡傛灉杩炵画 3 娆″け璐ワ紝涔熷洖閫€涓€绾с€?
- 鍥為€€鍙敼鍙樿绋嬬洰鏍囧拰淇濆瓨绛栫暐锛屼笉鎭㈠鏃ф潈閲嶏紝涔熶笉闄嶄綆鍒板垵濮?`cp=4` 浠ヤ笅銆?
- 鍚庡彴鑴氭湰鏂板 `-TargetCp` 鍙傛暟锛岄粯璁や粠绗竴涓棬 `4` 寮€濮嬨€?
- 鎴愬姛鏍囧噯鏀逛负纭畾鎬ц瘎浼伴€氳繃褰撳墠 checkpoint锛岃€屼笉鏄缁冮殢鏈洪噰鏍峰伓灏旇繃寮€?

#### 绾浆鍚戝姩浣滀笌缁熶竴鏃堕暱锛?026-11-27锛?

- 涓変釜鏈夋晥鍔ㄤ綔缁熶竴涓?`0.8 s`銆?
- turn_left/turn_right 鏀逛负鍙寜鏂瑰悜閿紝涓嶅啀鍚屾椂鎸?A锛沘ccelerate 浠嶄负 A-only銆?
- 璇ユ敼鍔ㄧ敤浜庤В鍐冲崱澧欐椂鈥滆浆鍚戝悓鏃跺姞閫熲€濇寔缁妸杞﹁締鎺ㄥ悜闅滅鐨勯棶棰橈紝骞朵负绾浆鍚戞彁渚涜嚜鐒跺噺閫熸仮澶嶇獥鍙ｃ€?
- checkpoint 鍗囩骇涓?v8锛屾棫 checkpoint 棣栨缁鏃?actor 鎸変笁鍔ㄤ綔鍏堥獙閲嶆柊鍒濆鍖栥€?

#### 鍊掕溅鍙嶆墦杞悜锛?026-11-27锛?

- 瀹炴祴绾?`Left/Right` 鍦ㄤ綆閫熷拰鍗″鏃朵笉瓒充互鏀瑰彉鏂瑰悜锛屽洜姝ゆ浛鎹㈠乏鍙宠浆鐨勬寜閿涔夈€?
- `turn_left = Down+B+Right`锛宍turn_right = Down+B+Left`锛屽埄鐢ㄥ€掕溅鏃剁浉鍙嶇殑杞悜鍏崇郴瀹屾垚鎺夊ご銆?
- 鍔ㄤ綔缁村害浠嶄负 3锛岄伩鍏嶆鐜囦笅闄?`20% 脳 5 = 100%` 瀵艰嚧鎵€鏈夊姩浣滆寮哄埗涓哄潎鍖€鍒嗗竷銆?
- checkpoint 鍗囩骇涓?v9锛屾棫 checkpoint 棣栨缁鏃?actor 鎸変笁鍔ㄤ綔鍏堥獙閲嶆柊鍒濆鍖栥€?

#### 鍓嶈繘閫熷害濂栧姳涓?0.4 绉掑€掕溅鍙嶆墦锛?026-11-27锛?

- Reference 閫熷害椤规敼涓虹函姝ｅ悜濂栧姳锛氭甯告柟鍚戜笖 signed speed鈮?00 鏃讹紝鎸?`1.0 脳 normalized_speed 脳 seconds` 杩炵画濂栧姳銆?
- 鍙嶅悜涓嶅啀涓庨€熷害椤归噸澶嶇綒锛屼粛鐢辩嫭绔嬬殑 `backwards=-10` 浜嬩欢澶勭悊銆?
- accelerate 淇濇寔 `0.8 s`锛宼urn_left/turn_right 鐨勫€掕溅鍙嶆墦缂╃煭涓?`0.4 s`銆?
- checkpoint 鍗囩骇涓?v10锛涙棫 checkpoint 棣栨缁鏃?actor 鎸変笁鍔ㄤ綔鍏堥獙閲嶆柊鍒濆鍖栥€?

#### 鍓嶈繘杞悜涓庡€掕溅鍙嶆墦鎷嗗垎锛?026-11-27锛?

- 灏嗗墠杩涜浆鍚戜笌鍊掕溅鍙嶆墦鎷嗘垚涓嶅悓鍔ㄤ綔锛岄伩鍏嶆妸鐩稿弽鎸夐敭璇箟娣锋垚涓€涓瓥鐣ュ姩浣溿€?
- 鏈夋晥鍔ㄤ綔 5 涓細accelerate銆乼urn_left銆乼urn_right銆乺everse_left_turn銆乺everse_right_turn銆?
- accelerate 涓?`A, 0.8 s`锛泃urn_left/turn_right 涓?`A+Left`/`A+Right, 0.4 s`锛況everse_left_turn/reverse_right_turn 涓?`Down+B+Right`/`Down+B+Left, 0.4 s`銆?
- 鍒濆姒傜巼涓?accelerate `0.40`锛屽叾浣欏洓涓姩浣滃悇 `0.15`锛涘悎娉曞姩浣滄鐜囧尯闂翠负 `[0.10, 0.60]`銆?
- checkpoint 鍗囩骇涓?v11锛涘姞杞?v1鈥搗10 checkpoint 鏃朵細淇濈暀瑙嗚涓诲共鍜?critic锛屼絾 actor 鎸変簲鍔ㄤ綔鍏堥獙閲嶆柊鍒濆鍖栥€?

#### 妯″瀷杈撳嚭涓庢帰绱㈡鐜囨贩鍚堬紙2026-11-27锛?

- 淇浜嗙‖姒傜巼鎶曞奖瀵艰嚧鎵€鏈夌姸鎬侀兘杈撳嚭鍥哄畾 `0.60/0.10...` 姒傜巼鐨勬搴﹂ケ鍜岄棶棰樸€?
- 璁粌琛屼负鍒嗗竷鏀逛负 `50% 脳 model_probability + 50% 脳 uniform_probability`銆?
- 浜斾釜鍔ㄤ綔鍏ㄩ儴鍙敤鏃舵鐜囪嚜鐒朵綅浜?`[0.10, 0.60]`锛屽悓鏃朵繚鐣欑綉缁滆緭鍑烘搴︺€?
- 閲囨牱鍜?PPO 鏇存柊浣跨敤鍚屼竴涓贩鍚堣涓哄垎甯冿紱纭畾鎬ц瘎浼颁娇鐢ㄨ鍒嗗竷鐨?argmax銆?
- checkpoint 鍗囩骇涓?v13锛屾棫 checkpoint 棣栨缁鏃?actor 鎸夊綋鍓嶅厛楠岄噸鏂板垵濮嬪寲銆?

#### 淇鍔ㄤ綔鍏堥獙鍒濆鍖栵紙2026-11-27锛?

- 淇 reset 鍓嶄复鏃垛€滀粎棣栧姩浣滃姞閫熲€濇帺鐮佽閿欒鐢ㄤ簬鍒濆鍖栧姩浣滃厛楠岀殑闂銆?
- 500 姝ュ疄楠岀殑 checkpoint 鍏堥獙瀹為檯涓?`accelerate=1.0`锛屼笉鑳界敤浜庤瘎浠锋甯镐簲鍔ㄤ綔璁粌銆?
- 鏂板鐙珛鐨?`racing_action_indices()`锛屽姩浣滃厛楠屽缁堣鐩栧叏閮?5 涓惎鐢ㄥ姩浣溿€?
- checkpoint 鍗囩骇涓?v14锛涘悗缁缁冧粠姝ｇ‘鍏堥獙寮€濮嬨€?

#### 杞悜鏃堕棿璋冩暣涓?0.6 绉掞紙2026-11-27锛?

- 鍥涚杞悜鍔ㄤ綔缁熶竴浠?`0.4 s` 寤堕暱鍒?`0.6 s`锛宎ccelerate 淇濇寔 `0.8 s`銆?
- 杩炵画涓ゆ杞悜涓婇檺浠嶄繚鐣欙紝鍥犳涓€娆℃仮澶嶇獥鍙ｆ€昏浆鍚戞椂闂翠负 `1.2 s`銆?
- checkpoint 鍗囩骇涓?v12锛涙棫 checkpoint 棣栨缁鏃?actor 鎸変簲鍔ㄤ綔鍏堥獙閲嶆柊鍒濆鍖栥€?

#### 鎭㈠鍓嶈繘閫熷害濂栧姳锛?026-11-27锛?

- 淇 Reference 妯″紡婕忔帴 `speed` 鍒嗛噺鐨勯棶棰樸€?
- 褰撳墠鍙湁 `isGoingBackwards=8` 涓?signed speed鈮?00 鏃朵骇鐢熸閫熷害濂栧姳锛涘叾浠栫姸鎬佺户缁娇鐢ㄩ€熷害缃氶」銆?
- 閫熷害鍒嗛噺鎸夋瘡涓€姝ュ搴旂殑妯℃嫙鏃堕棿杩炵画璁＄畻锛屼笉鍐嶅彧璁＄畻 checkpoint銆佸湴褰㈠拰鍙嶅悜浜嬩欢銆?

#### 鍙嶅悜鎯╃綒鍐嶆鎻愰珮锛?026-11-27锛?

- Reference 鍙嶅悜浜嬩欢鐢?`-10.0` 鎻愰珮涓?`-20.0`銆?
- 瑙﹀彂鏉′欢淇濇寔涓哄疄闄呮柟鍚戦敊璇垨 signed speed 涓鸿礋锛屽苟涓旀父鎴忓唴 `time` 璺ㄨ秺 10 鍗曚綅銆?

#### 鍊掕溅鍙嶆墦璞佸厤璐熼€熷害缃氾紙2026-11-27锛?

- `reverse_left_turn` 鍜?`reverse_right_turn` 鎵ц鏈熼棿涓嶈Е鍙?`backwards=-20`銆?
- 鍘熷洜鏄繖涓や釜鎭㈠鍔ㄤ綔蹇呴』鐭殏浜х敓璐熼€熷害鎵嶈兘瀹屾垚鎺夊ご銆?
- 闈炴硶鍙嶅悜鐘舵€佷粛浼氬缃氾紱瀹為檯鍔ㄤ綔涓嶅睘浜庡€掕溅鍙嶆墦鏃讹紝璐熼€熷害鐓у父瑙﹀彂鍙嶅悜缃氥€?
- 纰版挒銆佸湴褰€侀噸澶嶆柟鍚戝拰鍓嶈繘閫熷害濂栧姳閫昏緫涓嶅彉銆?

#### 纰版挒鎯╃綒閫傚害鎻愰珮锛?026-11-27锛?

- 纰版挒鍗虫椂鎯╃綒浠?`-0.5` 鎻愰珮鍒?`-2.0`銆?
- 浠嶇劧鍙湪 `hit` 鐨勯潪1鈫?涓婂崌娌胯Е鍙戜竴娆★紝鎸佺画鎺ヨЕ涓嶄細閫愬抚閲嶅鎵ｅ垎銆?

#### DQN v2锛?026-11-28锛?

- QNetwork 杈撳叆鏂板 18 缁翠笂涓€鍔ㄤ綔 one-hot锛宑heckpoint 鍗囩骇涓?`DQN_CHECKPOINT_VERSION=2`銆?
- DQNAgent 淇濆瓨 `previous_action` 鍜岃繛缁浆鍚戣鏁帮紝骞剁敓鎴愪笌 PPO 鐩稿悓鐨勫乏鍙充簰鏂ャ€佽浆鍚戝悗鍔犻€熷喎鍗存帺鐮併€?
- ReplayBuffer 鏂板褰撳墠/涓嬩竴鍔ㄤ綔鍘嗗彶銆佷笅涓€鐘舵€佸悎娉曞姩浣滄帺鐮侊紝浠ュ強 terminated+truncated 杈圭晫銆?
- DQN 鏇存柊鏀逛负 Double DQN锛歰nline network 閫夋嫨涓嬩竴鍔ㄤ綔锛宼arget network 璁＄畻璇ュ姩浣滅殑鐩爣 Q銆?
- 涓嬩竴鐘舵€?argmax 涓ユ牸鍙?`next_action_mask` 闄愬埗銆?
- 璇剧▼鐩爣鏀寔 cp4 璧峰銆佽繛缁垚鍔?3 娆¤嚜鍔ㄦ檵绾с€佽繛缁け璐ユ垨鏄庢樉鍥為€€鏃剁洰鏍囬檷绾с€?
- 姣忔鎴愬姛銆佹檵绾у拰鍥為€€閮借鐩栧悓涓€涓?`dqn_latest.pt`銆?
- 鏂板 `dqn_test.py`锛岄獙璇佸喎鍗存帺鐮併€丷eplayBuffer銆佽缁冦€乧heckpoint 淇濆瓨鍜屾棫缃戠粶鍘嗗彶杈撳叆鎵╃淮锛汣PU smoke test 宸查€氳繃銆?

#### 鍐欏叆鏉冮檺楠岃瘉锛?026-11-28锛?

- 鏈浠呰拷鍔犺灏忚妭锛岀敤浜庣‘璁?`note/` 鐩綍鍐欏叆鏉冮檺鍙敤锛屼笉淇敼浠讳綍鏃㈡湁鍐呭銆?
- 鍐欏叆鎴愬姛鍚庯紝寮€濮嬫寜 `note/RL_Algorithm_Review.md` 淇 PPO 鐩稿叧浠ｇ爜銆?

#### 鎸?`RL_Algorithm_Review.md` 鐨勪慨澶嶏細缁撴灉璁板綍锛?026-11-28锛?

**鐘舵€侊細浠ｇ爜宸叉敼锛屼絾鍏ㄩ儴鏈粡杩愯楠岃瘉銆?* 鏈疆鍦ㄥ啓瀹屼唬鐮佸悗娌℃湁鎵ц浠讳綍娴嬭瘯锛屼篃娌℃湁 `git init`銆備互涓嬪唴瀹瑰繀椤绘寜鈥滃緟楠岃瘉鈥濈悊瑙ｏ紝涓嶈兘褰撲綔宸蹭慨濂姐€?

**鏈墽琛岀殑楠岃瘉**

1. `git init` 涓庡熀绾挎彁浜わ細鏈墽琛屻€?
2. `python rl_review_test.py`锛氭湭鎵ц銆?
3. `python ppo_test.py`銆乣python dqn_test.py`锛氭湭鎵ц銆?
4. 浠讳竴鏂囦欢鐨?`py_compile`锛氭湭鎵ц銆?

**宸插啓鍏ョ殑鏀瑰姩**

1. 璺ㄥ湀杩涘害锛堟枃妗?2.1锛?
   - `observation.py` 鏂板 `RaceProgressTracker` 鍜?`progress_report()`锛沗race_progress()` 淇濈暀浣嗗湪 docstring 鏍囨敞涓嶅彲鐢ㄤ簬璁″垎銆?
   - 鍦堟暟鍙樺寲鏃剁疆 `_stale_cp`锛岀洿鍒拌鍒版槑鏄炬洿灏忕殑 cp 鎵嶈В闄わ紝瑕嗙洊 `(0,28)鈫?1,28)鈫?1,0)` 鍜岃烦甯т袱绉嶆儏褰€?
   - `fixed_mgba_env.py`銆乣enviroment.py`銆乣retro_env.py` 鐨勮绋嬪垽瀹氱粺涓€鏀硅 `reward.progress_tracker.progress`銆?

2. 濂栧姳锛堟枃妗?2.2锛?
   - `reward.py` 鐨?`_baseline()` 涓嶅啀鎶?prestart 璇绘暟锛堝 `lap=2005`锛夊綋浣滄湁鏁堣繘搴︼紝鏀逛负 `saw_prestart=True`銆?
   - 棣栨杩涘叆 `lap=0, cp=0` 閫氳繃 `_consume_start_reward()` 鍙彂涓€娆?start 濂栧姳锛涗袱涓垎鏀兘璁?lap=0 棣栨杩斿洖 0 濂栧姳銆?
   - `reference` 鍒嗘敮瀹岃禌鐢?`return 0.0` 鏀逛负鍙戞斁 `REFERENCE_REWARD["lap"]=800` 涓?`["finish"]=12000`銆?
   - 闂ㄥ鍔辨敼鎸?`best_progress` 鍒ゅ畾闃查噸澶嶅緱鍒嗭紝鍦堝鍔辨敼鎸?tracker 纭鐨?lap銆?

3. PPO rollout 閿欎綅锛堟枃妗?3.1锛?
   - `act()` 鍐崇瓥鍓嶅揩鐓у巻鍙插瓨鍏?`_pending_history`锛宍store()` 浣跨敤璇ュ揩鐓ц€岄潪 `_last_history`銆?
   - `behavior_logits` / `evaluate_actions` 鏂板 `mix` 鍙傛暟锛沗train_ppo.py` 姣忎釜 rollout 寮€澶寸敤 `config.exploration_mix(steps)` 鍐荤粨涓€娆°€?
   - `compute_gae` 鏂板鐙珛鐨?`episode_ends`锛歚dones` 鍙帶鍒?TD 鐩爣锛宍ends` 鎺у埗閫掑綊鎴柇銆?
   - 璇?GAE 娉勬紡闂鏂囨。鏈垪鍑猴紝鏄湰娆￠澶栧彂鐜般€?

4. 鎺㈢储姣斾緥锛堟枃妗?3.2锛?
   - `POLICY_EXPLORATION_MIX` 0.50 鈫?0.02锛屾柊澧?0.10 鈫?0.02 鐨?10000 姝ラ€€鐏€?
   - 纭畾鎬ц瘎浼版敼璇?`model_logits`锛屼笉鍐嶈娣峰悎鍚庣殑鍒嗗竷銆?

5. BC 鍒濆鍖栵紙鏂囨。 3.3锛?
   - 鏂板 `policy_reset_required(args, checkpoint)`锛宍--bc-init` 鏃惰繑鍥?False锛屼笉鍐嶆竻闆跺姩浣滃ご銆?
   - `demonstration.py` 褰曞埗鏃跺啓鍏?`action_names`锛涜缁冩椂涓㈠純瓒婄晫绱㈠紩骞剁粺璁″彲鏄犲皠鍔ㄤ綔銆?

6. DQN 鍏ュ彛锛堟枃妗?4.1 / 4.2锛?
   - `train.py` 涓ゅ鍜?`evaluate.py` 涓€澶勬敼涓?`agent.online.action_history_size`銆?
   - `train.py` 寮曞叆 `bootstrap`锛氱湡瀹炵粓姝㈡垨澶栭儴閲嶇疆缃?done锛屾椂闄?鍗′綇鎴柇缁х画 bootstrap銆?
   - 鏂板 `ReplayBuffer.clear()`锛岃绋嬫檵绾у拰鍥為€€鏃舵竻绌哄洖鏀俱€?

7. 鍔ㄤ綔鎺╃爜锛堟枃妗ｆ湭鍒楀嚭鐨勮€﹀悎闂锛?
   - `MAX_CONSECUTIVE_STEERING` 1 鈫?3锛宍repeat_action` -100.0 鈫?-0.5銆?
   - 鍘熺姸鎬佹槸姝婚攣锛氭帺鐮?1 娆″悗灏佹杞悜锛屽鑷?streak>2 鐨勭綒鍒嗘案涓嶈Е鍙戯紱涓€鏃︽斁瀹芥帺鐮侊紝-100 绔嬪埢鍘嬭繃鍗曟杩囬棬 +400銆備袱澶勫繀椤诲悓鏃舵敼銆?

8. 鍏ㄧ▼璇勪及锛堟枃妗?2.2 瑕佹眰锛?
   - `evaluate.py`銆乣evaluate_ppo.py` 鏂板 `--full-race`锛屽叧闂绋嬫棭鍋溿€?
   - episode 鏃ュ織鏂板 `max_lap`銆乣max_progress`銆乣finished`銆乣game_time`銆?

9. 甯ц竟鐣岋紙鏂囨。 2.3锛?
   - `fixed_mgba_env.py` 璁板綍 `frame_start`銆乣frame_end`銆乣frames_executed`锛涜绋嬪鍔卞崟鐙涓?`curriculum_reward`銆?

10. 鏂板 `rl_review_test.py`
    - 10 涓绾挎祴璇曪紝涓嶅惎鍔ㄦā鎷熷櫒锛氳繘搴﹁〃銆佽烦甯с€乸restart/鍊掕溅銆佷笁浠芥暀甯堣建杩瑰洖鏀俱€丟AE 杈圭晫銆侀€€鐏洸绾裤€丳PO 鍐荤粨缃戠粶姒傜巼姣斻€丏QN 鍏ュ彛銆佸厛楠岄噸缃€佸鍔卞熀绾夸笌瀹岃禌銆?

**宸茬煡椋庨櫓锛堟湭楠岃瘉锛?*

1. `train_ppo.py` 涓€斿嚭鐜拌繃 `agent.exploration_mix,,` 鍙岄€楀彿锛屽凡淇涓哄崟閫楀彿锛屼絾璇ユ枃浠朵粠鏈紪璇戯紝鏄渶鍙兘鐨勭涓€涓姤閿欑偣銆?
2. `ppo_test.py`銆乣dqn_test.py` 鐨勬柇瑷€宸叉寜鏂版帺鐮佽涔夋敼鍐欙紙鍏佽杩炵画 3 娆″悓鍚戣浆鍚戯級锛屾湭杩愯锛屽彲鑳戒笌 `racing_action_indices()` 瀹為檯鍙惎鐢?5 涓姩浣滅粍鍚堝啿绐併€?
3. `RaceProgressTracker` 瀵光€渓ap 鍙樺皬鈥濓紙鍊掕溅璺ㄧ嚎锛夋寜閲嶇疆浜庢柊鍦堣捣鐐瑰疄鐜帮紝鏁欏笀杞ㄨ抗鏈繀瑕嗙洊璇ユ牱鏈紝灞炴帹鏂€昏緫銆?
4. `enviroment.py` 鐨?reset 璺緞鏄惁涔熼噸寤?`RewardCalculator`锛堜粠鑰岄噸寤?tracker锛夋湭閫愯鏍稿銆?

**涓嬩竴姝?*

```powershell
cd ReinforceLearning\src
python -m py_compile config.py observation.py reward.py ppo_agent.py train_ppo.py train.py evaluate.py evaluate_ppo.py fixed_mgba_env.py enviroment.py retro_env.py demonstration.py agent.py rl_review_test.py
python rl_review_test.py
python ppo_test.py
python dqn_test.py
```

鍏堣繃 `py_compile`锛屽啀璺?`rl_review_test.py`锛岀劧鍚庤ˉ `git init` 涓庡熀绾挎彁浜ゃ€傜 3銆? 鏉￠闄╅渶瑕佺湡瀹?mGBA 鑱旇皟鎵嶈兘纭銆?

#### 绗竴鎵癸紙绗?1銆? 椤癸級锛氱粓鐐瑰抚璁″垎涓?PPO 璇剧▼鎭㈠锛?026-11-28锛?

**鎵ц鑳藉姏璇存槑锛氭湰鐜娌℃湁 shell/鎵ц宸ュ叿锛屾棤娉曡繍琛?Python銆?* 鍥犳鏈壒娆″彧浜や粯浠ｇ爜涓庢祴璇曪紝**娌℃湁浠讳綍杩愯缁撴灉**銆傛墍鏈夌粨璁哄潎涓洪槄璇讳唬鐮佸悗鐨勪汉宸ユ帹婕旓紝涓嶆槸瀹炴祴銆?

**绗?1 椤癸細缁堢偣甯х殑杩涘害涓庨噸澶嶅湀濂栧姳**

`reward.py` 涓や釜濂栧姳鍒嗘敮鐨勫畬璧涘潡閮藉仛浜嗕笁澶勪慨鏀癸細

1. 瀹岃禌甯х幇鍦ㄨ皟鐢?`self.progress_tracker.update(state)` 骞舵妸缁撴灉鍐欏叆 `info["progress"]`銆傚師鏉ュ畬璧涘潡鐩存帴杩斿洖锛岃繘搴﹀仠鍦ㄤ笂涓€閬撻棬锛?6锛夛紝鐜板簲涓?87銆?
2. reference 鍒嗘敮鐨勫湀濂栧姳鐢辨棤鏉′欢 `800` 鏀逛负 `800 脳 max(0, TOTAL_LAPS - best_lap)`锛屽苟缃?`best_lap = TOTAL_LAPS`銆傚凡鍦ㄦ瘮璧涗腑璇昏繃 lap=3 鐨勬儏鍐典笅 `remaining=0`锛屼笉鍐嶉噸澶嶅彂 800銆?
3. `self.ended` 鐨勬棭閫€鍒嗘敮涔熷啓鍏?`info["progress"]`锛屽洜姝ら噸澶嶈鍙栫粓鐐瑰抚杩斿洖 0 濂栧姳浣嗚繘搴︿粛鍙褰曘€?

custom 鍒嗘敮鐨勫湀濂栧姳鍘熸湰灏辨寜 `lap_reward(lap, best_lap)` 鍙彂鏈濂栫殑鍦堬紝鏈鍙ˉ浜嗚繘搴︽洿鏂般€?

浜哄伐鎺ㄦ紨鐨勪袱绉嶅抚搴忕粨鏋滐細

- 甯у簭 A锛歚(2,28) 鈫?瀹岃禌(3,28)`銆傚畬璧涘抚 tracker 鍒?lap 2鈫?锛岃繘搴?87锛宍remaining=1`锛岀涓夊湀 800锛屽畬璧?12000銆?
- 甯у簭 B锛歚(2,28) 鈫?姣旇禌涓?3,28) 鈫?瀹岃禌(3,28)`銆傛瘮璧涗腑閭ｅ抚杩涘害宸叉槸 87 骞跺彂 800锛宍best_lap=3`锛涘畬璧涘抚 `remaining=0`锛岀涓夊湀浠嶅彧 800銆?

**绗?2 椤癸細PPO 缁鏃惰绋嬬洰鏍囬€€鍥?cp=4**

`train_ppo.py`锛?

1. 鏂板妯″潡绾?`restore_curriculum(extra, default_floor)`锛屼粠 checkpoint extra 璇诲彇 `target_progress`锛堝吋瀹规棫鐨?`target_cp`锛夈€乣curriculum_floor`銆乣curriculum_successes`銆乣curriculum_failures`銆傛棫 checkpoint 缂鸿鏁版椂浠?0 寮€濮嬶紝浣嗕繚鐣欏凡鏈夌洰鏍囥€?
2. 鏂板 `sync_curriculum_extra()` 涓?`save_checkpoint(path)`锛屽洓澶?`agent.save(...)` 鍏ㄩ儴鏀逛负 `save_checkpoint(...)`锛屼繚璇佺洰鏍囥€佷笅闄愬拰涓や釜璁℃暟闅?checkpoint 淇濆瓨銆?
3. 缁鏃剁敤 `restore_curriculum` 瑕嗙洊 `env.target_progress` / `env.target_cp` 鍜屼笁涓鏁板櫒锛屽苟鎵撳嵃 `Resumed curriculum: ...`銆?

**椤哄甫鍙戠幇鐨勭涓変釜闂锛堝師闇€姹傛湭鍒楋級**

鍘熶唬鐮佸湪鏅嬬骇鍜屽洖閫€鏃堕兘鏄?*鍏堜繚瀛樸€佸悗娓呴浂璁℃暟鍣?*锛氭檵绾ф椂 checkpoint 閲屽瓨鐨勬槸 `successes=3`锛岀画璁悗涓€娆℃垚鍔熷氨浼氱珛鍒诲啀鏅嬬骇锛涘洖閫€鏃跺瓨鐨勬槸 `failures鈮?`锛岀画璁悗涓€娆″け璐ュ氨浼氱珛鍒诲啀鍥為€€銆傚凡鏀逛负淇濆瓨鍓嶅綊闆讹紝骞舵妸褰撴椂鐨勫€煎崟鐙紶缁欐棩蹇楀瓧娈?`success_number` / `consecutive_successes`銆?

**鏂板鍥炲綊娴嬭瘯锛坄rl_review_test.py`锛屽潎鏈繍琛岋級**

- `test_finish_frame_direct_jump`锛氬抚搴?A锛屾柇瑷€ progress=87銆佸湀濂栧姳鍚堣 2400锛堟瘡鍦?800锛夈€乺ewards finish=12000銆侀噸澶嶇粓鐐瑰抚 reward=0銆?
- `test_finish_frame_after_lap3`锛氬抚搴?B锛屽悓涓婃柇瑷€锛岄噸鐐归獙璇佺涓夊湀鍙 800銆?
- `test_finish_frame_custom_mode`锛歝ustom 妯″紡涓嬪悓鏍?progress=87 涓?finish 鍒嗛噺 > 0銆?
- `test_curriculum_checkpoint_round_trip`锛氱湡瀹炰繚瀛樺苟鍔犺浇 PPO checkpoint锛屾柇瑷€ target=8 / floor=4 / successes=2锛涙棫鏍煎紡 `{"target_progress": 8}` 淇濈暀鐩爣浣嗚鏁板綊闆讹紱绌?extra 鏃?`target=None`銆乣floor=4`锛涘苟鏂█缁鍚庡啀鎴愬姛涓€娆″彲杈惧埌鏅嬬骇闃堝€笺€?

**鏈畬鎴愮殑澶栭儴楠屾敹**

闇€姹備腑鐨勪袱椤瑰閮ㄩ獙鏀舵湰娆?*鏈兘鎵ц**锛屽洜涓烘病鏈夋墽琛屽伐鍏凤細

1. `evaluate_ppo.py --full-race` 涓?`evaluate.py --full-race` 鐨勬棩蹇楁鏌ャ€?
2. 姝ｅ紡璁粌鍏ュ彛鐨勨€滄檵绾у埌 8 鈫?淇濆瓨 鈫?榛樿缁鈥濈鍒扮楠岃瘉銆?

鍚姩鍓嶈鍏堣窇锛?

```powershell
cd ReinforceLearning\src
python -m py_compile config.py observation.py reward.py ppo_agent.py train_ppo.py train.py evaluate.py evaluate_ppo.py fixed_mgba_env.py enviroment.py retro_env.py demonstration.py agent.py rl_review_test.py
python rl_review_test.py
```

绗簩鎵癸紙绗?3銆? 椤癸級闇€瑕佺湡瀹?mGBA锛屽悓鏍蜂緷璧栧叿澶囨墽琛岃兘鍔涚殑鐜銆?

#### 鏈鏀硅繘鎬昏锛?026-11-28锛?

鏈妭鎶婃湰杞墍鏈夋敼鍔ㄦ寜鏂囦欢姹囨€伙紝渚夸簬涓€娆＄湅鍏ㄣ€傚墠闈袱涓皬鑺傛槸璇︾粏璁板綍锛屾湰鑺傚彧鍒楁竻鍗曞拰楠岃瘉鐘舵€併€?

**楠岃瘉鐘舵€侊細鍏ㄩ儴鏀瑰姩鍧囨湭杩愯楠岃瘉銆?* 鏈幆澧冩病鏈?shell 鎴?Python 鎵ц鍏ュ彛锛宍py_compile`銆佸崟鍏冩祴璇曞拰妯℃嫙鍣ㄨ仈璋冮兘鏈兘鎵ц銆備笅鏂囨墍鏈夐鏈熺粨鏋滈兘鏄浠ｇ爜鎺ㄦ紨锛屼笉鏄疄娴嬨€?

**鎸夋枃浠舵眹鎬?*

1. `config.py`
   - `MAX_CONSECUTIVE_STEERING` 1 鈫?3锛堝師鏉?1 娆¤浆鍚戝悗灏佹杞悜锛屽集閬撳熀鏈棤娉曢€氳繃锛夈€?
   - `REWARD_WEIGHTS["repeat_action"]` -100.0 鈫?-0.5锛堝師鏉ヤ竴娆￠噸澶嶈浆鍚戠綒鍒嗗帇杩囨暣閬撻棬鐨?+400锛夈€?
   - `POLICY_EXPLORATION_MIX` 0.50 鈫?0.02锛涙柊澧?0.10 鈫?0.02 鐨?10000 姝ラ€€鐏拰 `exploration_mix()` 鍑芥暟銆?
   - `REFERENCE_REWARD` 鏂板 `lap=800`銆乣finish=12000`锛堝師鏉?reference 妯″紡瀹岃禌杩斿洖 0锛岀瓥鐣ユ病鏈夊啿绾垮姩鏈猴級銆?

2. `observation.py`
   - 鏂板 `RaceProgressTracker`锛氭寜鍦堟暟鍜岃繃闂ㄩ『搴忕疮璁¤繘搴︼紝瑙ｅ喅 `(lap=1, cp=28)` 琚畻鎴?57 鐨勮櫄鍋囪烦鍗囷紝骞惰鐩栬烦甯т笌鍊掕溅璺ㄧ嚎銆?
   - 鏂板 `progress_report()`锛沗race_progress()` 淇濈暀涓哄師濮嬭瘖鏂嚱鏁板苟鍦?docstring 鏍囨敞涓嶅彲鐢ㄤ簬璁″垎銆?

3. `reward.py`
   - `_baseline()` 涓嶅啀鎶?prestart 璇绘暟锛堝 `lap=2005`锛夊綋鏈夋晥杩涘害銆?
   - 鏂板 `_consume_start_reward()`锛宻tart 濂栧姳鍙彂涓€娆°€?
   - 瀹岃禌甯х幇鍦ㄤ篃鏇存柊杩涘害骞跺啓鍏?`info["progress"]`锛堜慨 86 鈫?87锛夈€?
   - reference 鍒嗘敮鍦堝鍔辨敼涓哄彧鍙戞湭璁″鐨勫湀鏁帮紝瀹岃禌鍙﹀彂 12000銆?
   - `self.ended` 鏃╅€€鏃朵粛杩斿洖 `info["progress"]`锛岄噸澶嶇粓鐐瑰抚涓嶅姞鍒嗐€?

4. `ppo_agent.py`
   - `act()` 鍐崇瓥鍓嶅揩鐓у姩浣滃巻鍙插埌 `_pending_history`锛宍store()` 浣跨敤璇ュ揩鐓э紝淇 rollout 涓笂涓€鍔ㄤ綔閿欎綅銆?
   - `behavior_logits` / `evaluate_actions` 鏂板 `mix` 鍙傛暟锛宍set_exploration_mix()` 鏀寔鎸?rollout 鍐荤粨鎺㈢储姣斾緥銆?
   - 纭畾鎬ц瘎浼版敼璇?`model_logits`銆?
   - `compute_gae` 鏂板鐙珛鐨?`episode_ends`锛歚dones` 鍙帶鍒?TD 鐩爣锛宍ends` 鎺у埗閫掑綊鎴柇锛岄伩鍏嶆埅鏂?episode 鐨勪紭鍔垮€兼硠婕忓埌涓嬩竴灞€銆?

5. `train_ppo.py`
   - 鏂板 `policy_reset_required()`锛歚--bc-init` 鏃朵笉鍐嶇敤鍔ㄤ綔鍏堥獙瑕嗙洊鏁欏笀鍔ㄤ綔澶淬€?
   - 鏂板 `restore_curriculum()` 涓?`save_checkpoint()`锛岃绋嬬洰鏍囥€佷笅闄愩€佽繛缁垚鍔?澶辫触璁℃暟闅?checkpoint 淇濆瓨鍜屾仮澶嶏紝淇缁閫€鍥?cp=4銆?
   - 鏅嬬骇涓庡洖閫€鏀逛负淇濆瓨鍓嶅綊闆惰鏁板櫒锛岄伩鍏嶇画璁悗涓€姝ュ氨鍐嶆鏅嬬骇鎴栧洖閫€銆?
   - 姣忎釜 rollout 寮€澶村喕缁撲竴娆℃帰绱㈡瘮渚嬶紱鎴柇涓庣湡瀹炵粓姝㈠尯鍒?bootstrap锛涙棩蹇楁柊澧?`progress`銆乣frame_start`銆乣frame_end`銆乣curriculum_reward`銆?

6. `train.py` / `evaluate.py`锛圖QN锛?
   - 涓夊 `agent.network.action_history_size` 鏀逛负 `agent.online.action_history_size`锛屼慨澶嶆寮忓叆鍙?`AttributeError`銆?
   - 寮曞叆 `bootstrap` 鍙橀噺锛屽尯鍒嗙湡瀹炵粓姝笌鏃堕檺/鍗′綇鎴柇銆?
   - 璇剧▼鏅嬬骇涓庡洖閫€鏃舵竻绌?replay锛岄伩鍏嶆贩鍚堜笉鍚岄樁娈电殑缁堟璇箟銆?
   - `evaluate.py` 鏂板 `--full-race`锛屾棩蹇楁柊澧?`max_lap`銆乣max_progress`銆乣finished`銆乣game_time`銆?

7. `agent.py`
   - `ReplayBuffer.clear()`銆?

8. `evaluate_ppo.py`
   - 鏂板 `--full-race`锛涙棩蹇楁柊澧?`max_lap`銆乣max_progress`銆乣finished`銆乣game_time`銆?
   - 鎺㈢储姣斾緥涓嶅啀浣滀负鍔犺浇鍏煎鎬х‖鏍￠獙锛堢‘瀹氭€ц瘎浼颁笉浣跨敤瀹冿級銆?

9. `fixed_mgba_env.py` / `enviroment.py` / `retro_env.py`
   - 璇剧▼鍒ゅ畾缁熶竴鏀硅 `reward.progress_tracker.progress`锛屼笁涓悗绔叡鐢ㄥ悓涓€濂楄繘搴︺€?
   - `info` 鏂板 `progress`銆乣lap`銆乣cp`锛沠ixedmgba 棰濆璁板綍 `frame_start`銆乣frame_end`銆乣frames_executed`銆乣curriculum_reward`銆?

10. `demonstration.py`
    - 褰曞埗鏃跺啓鍏?`action_names`锛屼究浜庢寜璇箟鏄犲皠鑰屼笉鏄寜缂栧彿銆?
    - 璁粌鏃朵涪寮冭秺鐣岀储寮曞苟缁熻鍙槧灏勫姩浣滄暟閲忋€?

11. 鏂板 `rl_review_test.py`
    - 14 涓绾挎祴璇曪紝涓嶅惎鍔ㄦā鎷熷櫒锛氳繘搴﹁〃銆佽烦甯с€乸restart/鍊掕溅銆佹暀甯堣建杩瑰洖鏀俱€丟AE 杈圭晫銆佹帰绱㈤€€鐏€丳PO 鍐荤粨缃戠粶姒傜巼姣斻€丏QN 鍏ュ彛銆佸姩浣滃厛楠岄噸缃€佸鍔卞熀绾裤€佺粓鐐瑰抚涓ょ甯у簭銆乧ustom 妯″紡銆佽绋?checkpoint 寰€杩斻€?

**浼樺厛澶勭悊鐨勪袱椤癸紙鏈闇€姹傜 1銆? 椤癸級**

1. 缁堢偣甯ц繘搴︿笌閲嶅鍦堝鍔憋細瀹岃禌甯ф洿鏂拌繘搴︼紙87锛夛紝鍦堝鍔卞彧鍙戞湭璁″鐨勫湀鏁帮紙绗笁鍦堝悎璁?800锛夛紝瀹岃禌濂栧姳鍗曠嫭鍙戜竴娆★紙12000锛夛紝閲嶅缁堢偣甯т笉鍔犲垎銆?
2. PPO 璇剧▼鐩爣锛氫繚瀛樺苟鎭㈠鐩爣銆佷笅闄愬拰涓や釜璁℃暟锛涙棫 checkpoint 缂鸿鏁版椂浠?0 寮€濮嬩絾淇濈暀宸叉湁鐩爣锛涗粠闆惰缁冧粛浠?cp=4 寮€濮嬨€?

**宸茬煡鏈獙璇侀闄?*

1. `rl_review_test.py`銆乣ppo_test.py`銆乣dqn_test.py` 鍧囨湭杩愯銆?
2. 娴嬭瘯鏂█鎸夋柊鎺╃爜璇箟锛堝厑璁歌繛缁?3 娆″悓鍚戣浆鍚戯級鏀瑰啓锛屽彲鑳戒笌 `racing_action_indices()` 瀹為檯鍙惎鐢ㄩ儴鍒嗗姩浣滅粍鍚堜笉涓€鑷淬€?
3. 鍊掕溅璺ㄧ嚎鐨?tracker 璇箟灞炴帹鏂紝鏁欏笀杞ㄨ抗鏈繀瑕嗙洊銆?
4. 缁堢偣甯ц鍒嗕笌璇剧▼鎭㈠鐨勫閮ㄩ獙鏀讹紙`--full-race` 鏃ュ織妫€鏌ャ€佹檵绾р啋淇濆瓨鈫掔画璁鍒扮锛夋湭鎵ц銆?

**鍚姩妫€鏌ラ『搴?*

```powershell
cd ReinforceLearning\src
python -m py_compile config.py observation.py reward.py ppo_agent.py train_ppo.py train.py evaluate.py evaluate_ppo.py fixed_mgba_env.py enviroment.py retro_env.py demonstration.py agent.py rl_review_test.py
python rl_review_test.py
```

鍏ㄧ豢鍚庡啀杩涚浜屾壒锛堢 3銆? 椤癸級锛岄偅涓ら」闇€瑕佺湡瀹?mGBA銆?

#### 杞悜鍚庣煭鍔犻€熶笌璇剧▼鍏ㄧ▼闃舵锛?026-11-28锛屾柊涓€杞級

**楠岃瘉鐘舵€侊細浠ｇ爜涓庣绾挎祴璇曞凡鍐欏叆锛屼絾娌℃湁鎵ц浠讳綍鍛戒护銆?* 鏈幆澧冧粛鏃?shell/Python 鍏ュ彛銆備笅闈㈡墍鏈夌粨璁烘潵鑷槄璇讳唬鐮佹帹婕斻€備綘閭欢涓€滀笂杞凡瀹炴祴閫氳繃鈥濈殑鏄綘閭ｄ晶鐨勮繍琛岀粨鏋滐紝鎴戞棤娉曞鐜般€?

**涓€銆佽浆鍚戝悗鍔犻€?0.2 绉?*

1. `config.py`
   - 鏂板 `POST_TURN_ACCEL_SECONDS = 0.2`銆乣TURN_ACTIONS`锛堝洓绉嶈浆鍚戯級銆乣ACTION_DURATION_RULE_VERSION = 2`銆?
   - `FIXED_ACTION_DURATIONS["accelerate"]` 浠嶄负 0.8銆?
   - 鏂板鍏变韩鍑芥暟 `resolve_action_duration(action, previous_action)` 涓?`action_frames(duration)`銆?
2. 涓変釜鍚庣锛坄fixed_mgba_env.py`銆乣enviroment.py`銆乣retro_env.py`锛?
   - 鏂板 `self._last_executed_action`锛屽湪 `__init__` 涓?`reset()` 閲屾竻绌恒€?
   - 鏃堕暱鍦ㄥ己鍒惰捣姝ユ浛鎹?*涔嬪悗**鎵嶈В鏋愶紝鍙湪瀹為檯鎵ц鍔犻€熶笖涓婁竴瀹為檯鍔ㄤ綔涓鸿浆鍚戞椂鍙?0.2 绉掋€?
   - 鎴愬姛鎵ц鍚庢墠鍐欏叆鍘嗗彶锛沗info` 鏂板 `requested_frames`銆乣previous_action`锛宖ixedmgba 鍙︽湁 `frames_executed`銆?
3. 鏃ュ織
   - `train_ppo.py` 鐨勫姩浣滃悕鏍囩鏀逛负鍙惈鍔ㄤ綔鍚嶏紝涓嶅啀鎷?`:0.80s`锛屽疄闄呮椂闀垮崟鍒楄褰曪紱鍚﹀垯姣忔鍔犻€熼兘浼氭樉绀烘垚 0.8 绉掋€?
   - PPO 璁粌涓庤瘎浼版棩蹇楁柊澧?`requested_frames`銆乣frames_executed`銆乣previous_action`銆?
4. checkpoint
   - PPO 涓?DQN 鐨勫厓鏁版嵁鍐欏叆 `action_duration_rule_version` 鍜?`post_turn_accel_seconds`銆?
   - PPO 姝ｅ紡缁涓?`evaluate_ppo.py` 鍙戠幇瑙勫垯鐗堟湰涓嶅悓鏃剁洿鎺ユ姤閿欙紝鑰屼笉鏄嬁鏃ф椂闀胯鍒欏幓璇勫垎銆?

甯ф暟鎺ㄦ紨锛歚round(0.2 脳 59.7275) = 12`銆乣round(0.6 脳 59.7275) = 36`銆乣round(0.8 脳 59.7275) = 48`銆傝繖鏄函绠楁湳锛?*瀹為檯鎸夐敭鏄惁鐪熺殑淇濇寔浜?12 甯ч渶瑕佸湪 mGBA 涓婇獙璇?*銆?

**浜屻€佷笁鍦堝畬璧涜璇剧▼璁版垚澶辫触**

鏂板妯″潡 `curriculum.py`锛孭PO 涓?DQN 鍏辩敤锛?

1. `phase` 鍒嗕负 `checkpoint` 涓?`full_race`銆傛帉鎻?84 鍚庤繘鍏ュ叏绋嬮樁娈碉紝`target` 鍙樹负 `None`锛岀幆澧冩嵁姝ゅ叧闂鏌ョ偣鎻愬墠缁堟銆?
2. `is_success()`锛歚reason == "finish"` 鐩存帴璁℃垚鍔燂紱鍏ㄧ▼闃舵鍏朵粬鎯呭喌涓€寰嬩笉绠楋紱妫€鏌ョ偣闃舵鍙湁`缁堟涓旇揪鏍嘸鎵嶇畻鎴愬姛锛屾埅鏂案涓嶇畻锛堝嵆浣垮悓涓€姝ヨ繘搴﹁秺杩囦簡闃堝€硷級銆?
3. `record()` 璐熻矗杩炵画鎴愬姛/澶辫触璁℃暟銆佹檵绾с€佸洖閫€锛涘叏绋嬮樁娈靛彧璁℃暟锛屼笉浜х敓鏂版暟鍊肩洰鏍囥€?
4. `to_extra()` / `restore()`锛氫繚瀛樺拰鎭㈠ `curriculum_phase`銆乼arget銆乫loor銆佷袱涓鏁般€傛棫 checkpoint 缂鸿鏁颁粠 0 寮€濮嬶紱鐩爣 88 鏄犲皠涓哄叏绋嬮樁娈点€?
5. `train_ppo.py` 涓?`train.py` 鐨勮绋嬪垎鏀叏閮ㄦ敼璋冭妯″潡锛屽垹鎺変簡鍘熸潵鍐呰仈鐨勬檵绾?鍥為€€浠ｇ爜銆?

鍚屾椂淇浜嗗師瀹炵幇鐨勪竴涓『搴忛敊璇細鏅嬬骇鍜屽洖閫€閮芥槸鍏堜繚瀛樸€佸悗娓呴浂璁℃暟锛屽鑷?checkpoint 閲屽瓨鐨勬槸鍒氭弧鐨?3銆傜幇鍦ㄥ厛褰掗浂鍐嶄繚瀛樸€?

**涓夈€佸叆鍙ｈˉ榻愶紙閮ㄥ垎瀹屾垚锛?*

- PPO `--episodes`锛氳揪鍒颁笂闄愭椂涓嶅啀鐩存帴 break锛屾敼涓哄厛瀵归潪绌虹紦鍐插尯鍋?GAE 涓庢洿鏂帮紝鍐嶄繚瀛樺苟閫€鍑恒€?
- DQN锛氭棩蹇楁柊澧?`grad_updates`锛堢疮璁℃搴︽洿鏂版鏁帮級涓?`replay_size`锛堝洖鏀炬睜澶у皬锛夛紝鍥犱负璇剧▼鍒囨崲浼氭竻绌哄洖鏀炬睜銆?

**鏈畬鎴愮殑閮ㄥ垎锛堥渶瑕佸瀹炶鏄庯級**

1. 绀烘暀璇箟鏄犲皠**鏈仛**銆俙demonstration.py` 浠嶅彧妫€鏌ョ紪鍙锋槸鍚﹁惤鍦?0鈥?7锛屾棤娉曞彂鐜扳€滅紪鍙峰悎娉曚絾鍔ㄤ綔鍚箟宸插彉鈥濄€傛寜鍔ㄤ綔鍚嶄笌鎸夐敭璇箟閲嶆槧灏勩€佹棫缂栧彿鍗曠嫭缁熻銆丅C 绉讳氦鍓嶅悗杈撳嚭涓€鑷存€ч獙璇侀兘娌℃湁瀹炵幇銆?
2. DAgger 姣忔鍙彁浜や竴娆″巻鍙茬殑鏀瑰姩**鏈仛**銆?
3. `evaluate.py`锛圖QN锛夊皻鏈姞鍏ュ姩浣滄椂闀胯鍒欑増鏈牎楠岋紝鍙湁 PPO 渚у姞浜嗐€?

**鏂板绂荤嚎娴嬭瘯锛堝潎鏈繍琛岋級**

- `test_post_turn_accel_duration`锛氶獙鏀朵綘缁欑殑浜旂搴忓垪锛屼互鍙?12/36/48 甯с€?
- `test_curriculum_full_race_phase`锛氭帉鎻?84 鈫?鍏ㄧ▼闃舵 鈫?涓夋 finish 鍏ㄨ鎴愬姛锛涜繘搴?87 浣嗘棤 finish 淇″彿鏃朵笉璁℃垚鍔燂紱鎴柇鍗充娇瓒婇槇涔熶笉绠楋紱閲嶅惎鍚庝粛鍦ㄥ叏绋嬶紱鏃?88 鏄犲皠涓哄叏绋嬨€?
- `test_curriculum_streak_resume`锛氱洰鏍?8銆佷袱娆℃垚鍔熷悗淇濆瓨锛屾仮澶嶅啀鎴愬姛涓€娆″崌鍒?12銆?
- 淇浜?`test_curriculum_checkpoint_round_trip`锛氭柊琛屼负涓嬩粠闆惰缁冪殑鐩爣鏄?4 鑰屼笉鏄?None銆?

**鏈€鍏堣楠岃瘉鐨勪笁涓粨鏋?*

1. 杞悜鍚庣涓€娆″姞閫熻姹?**12 甯?*锛屼笅涓€娆＄洿绾垮姞閫熸仮澶?**48 甯?*銆?
2. 姝ｅ紡瀹岃禌鍦ㄨ绋嬩腑**涓€瀹氳涓烘垚鍔?*锛屼笉鍐嶅洖閫€鍒?84銆?
3. 杩欎袱绉嶆儏鍐靛湪鈥滆繘搴?87銆乫inish 灏氭湭鍑虹幇鈥濇椂**涓嶆彁鍓嶈鎴愬姛**銆?

鍛戒护锛?

```powershell
cd ReinforceLearning\src
python -m py_compile config.py curriculum.py observation.py reward.py ppo_agent.py train_ppo.py train.py evaluate.py evaluate_ppo.py fixed_mgba_env.py enviroment.py retro_env.py agent.py rl_review_test.py
python rl_review_test.py
python ppo_test.py
python dqn_test.py
```

**闇€瑕佺湡瀹?mGBA 鎵嶈兘鍋氱殑閮ㄥ垎**锛堟湰娆℃湭浜や粯锛?

1. 鎸夐敭寮€濮嬪抚/閲婃斁甯?閬ユ祴甯?鎴浘甯у洓鑰呭鍚屼竴鍐崇瓥杈圭晫鐨勯獙璇侊紝浠ュ強 12 甯ф槸鍚︾湡淇濇寔浜?12 甯с€?
2. 鍚屼竴瀛樻。閲嶆斁涓庝汉涓哄欢杩熼噸鏀剧殑瀵规瘮鏃ュ織銆?
3. 鍙楅檺浜哄伐椹鹃┒鍏ュ彛涓庝笁鍦堝彲杈炬€х粨璁恒€?
4. PPO/DQN 鍚?1,000 姝ョ湡瀹炵煭璁粌銆佺湡瀹?checkpoint 璇勪及涓庡悗缁暱璁粌銆?

#### 鍙嶅悜鍗崇粓姝笌鍏ㄦ濂栧姳锛?026-11-28锛?

**鑳屾櫙**锛?00 姝?PPO 纭畾鎬х瓥鐣ュ缂╁埌鍙細鍊掕溅鍙嶆墦銆傚師鍥犳槸 `reward.py` 鐨勬棫璞佸厤锛氳溅澶村弽鍚戞椂锛屽彧鏈?`reverse_left_turn` / `reverse_right_turn` 涓嶆墸 -20锛屽叾浠栧姩浣滈兘鎵ｃ€備簬鏄€滃€掕溅鍙嶆墦鈥濇垚浜嗗敮涓€涓嶆尐缃氱殑鍔ㄤ綔锛岃€?`MAX_BACKWARDS_DECISIONS=20` 鍙堣瀹冭兘寰堝揩缁撴潫鍥炲悎銆?

**鍏堢籂姝ｄ竴涓簨瀹?*锛歚isGoingBackwards` 鐨勬甯稿€兼槸 **0/8**锛屽弽鍚戝€兼槸 **16/24**锛坄BACKWARDS_THRESHOLD=15`锛夛紝涓嶆槸鈥? 鎴?16鈥濄€傛妸 8 褰撳弽鍚戙€?4 褰撴甯镐袱涓兘閿欍€?

**鏀瑰姩**

1. `config.py`
   - `TERMINATE_ON_BACKWARDS=True`銆乣BACKWARDS_TERMINATION_GRACE=1`銆乣BACKWARDS_TERMINATION_PENALTY=0.0`銆?
   - `REWARD_STEP_OFFSET=16.0`锛氭瘡娆″喅绛栧鍔卞姞璇ュ父閲忋€?15 鏄崟姝ユ渶澶х綒椤癸紝鎵€浠?16 鏄繚璇侀潪璐熺殑鏈€灏忓€笺€?
2. `reward.py`锛坮eference 鍒嗘敮锛?
   - 鏂板 `backwards_streak`锛宍reset()` 娓呴浂銆?
   - 鍙嶅悜杩炵画鍒拌揪 `GRACE` 娆℃椂鐩存帴 `terminated`锛宍reason="backwards_terminated"`锛屽鍔变负 0 + offset銆傚師鎸夊姩浣滆眮鍏嶇殑浠ｇ爜涓嶅啀鍐冲畾鎴愯触銆?
   - 鎵€鏈夋櫘閫氭鍜屽畬璧涙鐨勮繑鍥炲€奸兘鍔犱笂 `REWARD_STEP_OFFSET`銆?
   - `info` 鏂板 `isGoingBackwards`锛堝師濮嬪€硷級涓?`backwards_streak`锛屼究浜庡鐓у睆骞曡鍛婂鏍?8 鐨勫惈涔夈€?
3. `rl_review_test.py` 鏂板涓や釜鐢ㄤ緥
   - `test_backwards_termination`锛?/8 涓嶇粓姝紱16/24 缁堟涓斿鍔辩瓑浜?offset銆?
   - `test_reward_steps_are_non_negative`锛氬湴褰?+ 鎾炲鍚屼竴鎯呭喌涓嬩粛 鈮?0銆?

**鎴戜富鍔ㄦ寚鍑虹殑涓や釜鍓綔鐢?*

1. ~~`GRACE=1` 鏃讹紝涓や釜鍊掕溅鍙嶆墦鍔ㄤ綔鍙樻垚鑷潃閿畘~ 鈥斺€?**杩欐潯宸茶绾犳锛屼笉鎴愮珛**銆傚€掕溅鍙嶆墦鏄?`down+B+宸?鍙砢锛堝埞杞﹀€掕溅 + 杞悜锛夛紝杞﹀ご浠嶆湞鍓嶏紝鍙槸閫熷害鍙樿礋銆傜粓姝㈠彧鐪嬫湞鍚戞爣蹇楋紝鎵€浠ュ€掕溅涓嶄細琚粓姝€?
2. 姣忔鍥哄畾鍔犲垎涔熶細濂栧姳鈥滃師鍦扮（韫€濄€備竴灞€绾?430 娆″喅绛?脳 16 鈮?6900锛岃€屽畬璧?12000銆佷笁鍦堝悎璁＄害 17000銆傝嫢绛栫暐瀛︿細纾ㄨ弓鑰屼笉鏄帹杩涳紝鍏堥檷 `REWARD_STEP_OFFSET`銆?

**鏈淇锛堝悓鏃ワ紝鐢ㄦ埛鎸囧嚭锛?*

1. 鎴戞渶鍒濈敤 `is_direction_forward()` 鍒ゅ弽鍚戠粓姝紝浣嗚鍑芥暟鍖呭惈 `signed_speed >= 0`锛屼細鎶婃甯稿€掕溅锛堣溅澶存湞鍓嶃€侀€熷害涓鸿礋锛夊綋鎴愬弽鍚戝苟绔嬪嵆缁堟銆傚凡鏀逛负鍙湅 `isGoingBackwards > BACKWARDS_THRESHOLD`銆?
2. 娴嬭瘯鏂板涓€渚嬶細`isGoingBackwards` 涓?0/8 浣?`speed=-240` 鏃?*涓嶅緱缁堟**锛屼笖鍙嶅悜缃氫粛鐓у父鍙戞斁銆?
3. 鏃х殑鎸夊姩浣滆眮鍏嶏紙`action not in REVERSE_TURN_ACTIONS`锛夊凡褰诲簳鍒犻櫎锛屽嵆鍊掕溅涔熶笉鍐嶅厤缃氥€?00 姝ュ缂╃殑鐪熸鍘熷洜鏄€滃€掕溅鍙嶆墦鑳介伩寮€ -20 涓旇兘蹇€熺粨鏉熷洖鍚堚€濄€?

**鏈墽琛?*锛氭湰鐜浠嶆棤鎵ц鍏ュ彛锛屾柊澧炴祴璇曟湭杩愯銆?

#### 鎸夆€滃叏姝?+ 鏈濆悜閿欒鍗崇粓姝⑩€濋噸璋冨鍔卞昂搴︼紙2026-11-28锛?

**鏍稿缁撴灉**锛氫笂涓€姝ョ殑涓ゆ潯瑕佹眰閮藉彧瀹屾垚浜嗕竴鍗娿€?

1. offset 鍙姞鍦ㄤ袱鏉¤繑鍥炶矾寰勪笂锛宍finished/aborted` 涓?`too_many_wall_hits` 涓ゆ潯浠嶆槸鍘熷鍜屽€笺€?
2. 缃氶」浠嶄负 `terrain=-15`銆乣backwards=-20`銆乣wall=-2`锛屽悓涓€甯у彔鍔犲悗 `16-35=-19`锛屼笉淇濊瘉涓烘銆?
3. 鏃堕棿缃?`-1.0/-0.5` 鍙湪 `race_state==115`锛圱ime Trial锛夎Е鍙戯紝Race 妯″紡鎶ュ憡 `113`锛?*浠庢湭鐢熸晥杩?*銆?

**鏈璋冩暣**

1. 缃氶」鏁翠綋缂╁皬锛歚wall=-0.5`銆乣terrain=-0.5`銆乣backwards=-0.5`銆乣time=-0.01`銆乣time_fast=-0.005`銆?
2. `REWARD_STEP_OFFSET` 16.0 鈫?2.0銆傛渶鍧忓悓鏃剁綒 `0.5+0.5+0.5+0.01=1.51`锛宍2.0-1.51=0.49>0`銆?
3. offset 琛ラ綈鍒?`finished/aborted` 涓庢挒澧欐彁鍓嶇粓姝袱鏉¤矾寰勶紝鐜板湪鍥涙潯杩斿洖璺緞涓€鑷淬€?
4. 纾ㄨ弓椋庨櫓澶у箙涓嬮檷锛?30 娆″喅绛?脳 2 = 860锛岃繙浣庝簬瀹岃禌 12000锛堟棫鍊?16 鏃朵负 6900锛屽嵄闄╋級銆?
5. `test_reward_steps_are_non_negative` 鏀逛负浠庨厤缃帹瀵兼渶鍧忔儏鍐碉紝骞舵柇瑷€ `offset 脳 430 < finish`銆?

**淇濈暀涓嶅彉**锛歚TERMINATE_ON_BACKWARDS=True` + `GRACE=1`锛屽彧鐪?`isGoingBackwards > 15`锛屽€掕溅鍙嶆墦涓嶄細琚鏉€锛涚粓姝㈡鍙彂 offset銆?

#### 鏀逛负绾鍚戝鍔憋紙2026-11-28锛?

**鍔ㄦ満**锛氬彧瑕?return 閲屽瓨鍦ㄨ礋椤癸紝灏变細浜х敓鈥滃弽姝ｄ篃鎷夸笉鍒版洿楂樺鍔憋紝涓嶅鎺夊ご鑷潃鈥濈殑灞€閮ㄦ渶浼樸€傚彧瑕佽繕鏈夊噺娉曪紝鈥滅户缁帺鈥濆氨鍙兘姣斺€滅粨鏉熷洖鍚堚€濇洿浜忋€?

**鏀规硶**锛氱綒鍒嗕笉鍐嶆槸鍑忔硶锛岃€屾槸鈥滄嬁涓嶅埌濂栧姳鈥濄€?

1. `REFERENCE_REWARD` 鐨?`wall` / `terrain` / `time` / `time_fast` / `backwards` 鍏ㄩ儴璁句负 `0.0`锛堜繚鐣欓敭鍚嶏紝鏃ュ織浠嶄細杈撳嚭鍒嗛噺锛夈€?
2. `REWARD_STEP_OFFSET = 2.0` 淇濈暀锛屼絾鍚箟鍙樻垚鈥滃瓨娲诲熀纭€濂栧姳鈥濓細璁┾€滅户缁┚椹垛€濅弗鏍间紭浜庘€滅粨鏉熷洖鍚堚€濄€傚叏灞€绾?860锛岃繙浣庝簬瀹岃禌 12000銆?
3. 濂藉潖鐨勫尯鍒嗗畬鍏ㄩ潬姝ｅ悜濂栧姳锛氬彧鏈夌湡姝ｆ帹杩涳紙杩囬棬 +280銆佽繃鍦?+800銆佸畬璧?+12000锛夋墠鑳芥嬁鍒般€?
4. `test_reward_steps_are_non_negative` 鍗囩骇涓猴細
   - 鏂█ `REFERENCE_REWARD` 閲屾病鏈変换浣曡礋鍊硷紱
   - 鏂█ `offset 脳 430 < finish`锛?
   - 閬嶅巻姣忔鐨勬瘡涓?component锛屽潎 >= 0銆?
5. `test_backwards_termination` 鏇存柊锛氬€掕溅涓嶅啀鎵ｅ垎锛屼絾涔熸嬁涓嶅埌浠讳綍鍓嶈繘濂栧姳銆?

**鍓綔鐢紙闇€瑙傚療锛?*锛氬け鍘绘挒澧?鍦板舰濉戝舰鍚庯紝绛栫暐鍙兘闀挎湡鍦ㄨ崏鍦颁笂鎱㈡參韫€傚畠鎷夸笉鍒拌繃闂ㄥ鍔憋紝鎵€浠ヤ笉浼氭槸鏈€浼樿В锛屼絾浼氬湪鏃╂湡澶ч噺鍑虹幇銆傝嫢 500 姝ュ悗纭锛屽彲閫夊仛娉曟槸鎶娾€滃畨鍏ㄨ椹垛€濇敼涓?*姝ｅ悜灏忓鍔?*锛堝姣忔 +0.05 濂栧姳鏈挒澧欙級锛岃€屼笉鏄仮澶嶈礋缃氥€?

**鏈墽琛?*锛氬叏閮ㄦ敼鍔ㄤ粛鏈繍琛屻€?

#### 缃氶」鏀逛负鈥滄嬁涓嶅埌姝ｅ鍔扁€濓紝骞舵姮楂樺師鏈夋濂栧姳锛?026-11-28锛?

**闂**锛氫笂涓€鐗堟妸缃氶」鐩存帴璁句负 `0.0`銆傝繖娑堥櫎浜嗚嚜鏉€鍔ㄦ満锛屼絾涔熷け鍘讳簡鈥滃樊琛屼负 vs 濂借涓衡€濈殑鍖哄垎搴︹€斺€旀挒澧欏拰骞插噣琛岄┒鎷垮埌鐨勫鍔卞畬鍏ㄤ竴鏍枫€?

**鏀规硶**锛氱綒椤逛繚鐣欎负 0锛屾柊澧炰竴涓笌涔嬩簰琛ョ殑**姝ｅ€煎鍔?*锛屽悓鏃舵妸鍘熸湁姝ｅ鍔辨垚鍊嶆姮楂樸€?

1. `REFERENCE_REWARD` 鏂板 `clean_step = 1.0`锛氬悓鏃舵弧瓒斥€滄湭鎾炲 + 鍦板舰瀹夊叏 + 鏈濆悜姝ｅ父 + 闈炶礋閫熷害鈥濇椂鍙戞斁銆傚樊琛屼负涓嶆槸琚墸鍒嗭紝鑰屾槸鎷夸笉鍒拌繖浠藉鍔便€?
2. 鍘熸湁姝ｅ鍔辩粺涓€缈诲€嶏細
   - `checkpoint_numerator` 8700 鈫?17400锛堝崟闂?400 鈫?**800**锛?
   - `lap` 800 鈫?**1600**
   - `finish` 12000 鈫?**24000**
3. `REWARD_STEP_OFFSET` 淇濇寔 2.0銆備簬鏄細
   - 骞插噣姝?= `2 + 1 = 3`
   - 鎾炲/鑽夊湴姝?= `2`
   - 涓よ€呴兘鏄锛屼絾宸窛 50%
4. `reward.py` 鍦ㄦ挒澧欐娴嬩箣鍚庤绠?`clean_step`锛屽苟鍐欏叆 `info["clean_step"]` 渚夸簬鏃ュ織鏍告煡銆?
5. 娴嬭瘯鏂板涓ゆ潯涓嶅彉寮忥細
   - `REFERENCE_REWARD` 涓笉寰楀嚭鐜拌礋鍊硷紱
   - `lap > 430 脳 (offset + clean_step)`锛岄槻姝⑩€滅（韫紡骞插噣鍦堚€濊儨杩団€滃揩閫熻剰鍦堚€濄€?

**鐜板湪鐨勯噺绾?*

| 浜嬩欢 | 鏁板€?|
|---|---|
| 姣忔瀛樻椿 | +2.0 |
| 骞插噣涓€姝?| 棰濆 +1.0 |
| 杩囦竴涓棬 | +800 |
| 杩囦竴鍦?| +1600 |
| 瀹岃禌 | +24000 |
| 鎾炲 / 鑽夊湴 / 鍊掕溅 / 鏃堕棿 | 0锛堜笉鎵ｏ紝涔熸嬁涓嶅埌 clean_step锛?|

鏁村眬骞插噣姝ユ敹鐩婁笂闄?`430 脳 3 = 1290`锛屼粛杩滀綆浜庡崟鍦堝鍔?1600 涓庡畬璧?24000銆?

**鏈墽琛?*锛氶厤缃笌娴嬭瘯宸叉敼锛屼絾鏃犳墽琛屽叆鍙ｉ獙璇併€?

#### 缃氶」娓呴浂鏍稿锛?026-11-28锛?

**鏍稿缁撹**锛歚REFERENCE_REWARD` 閲?`wall` / `time` 宸茬粡鏄?`0.0`锛屼絾 `REWARD_WEIGHTS` 閲岃繕鐣欑潃璐熷€硷紝鍏朵腑 **`repeat_action = -0.5` 鍦?reference 妯″紡涓嬬収鏍风敓鏁?*鈥斺€斿畠鍦?`fixed_mgba_env.step()` 閲岃鐩存帴鍔犲埌 reward锛屼笉缁忚繃濂栧姳妯″紡鍒嗘敮銆傝繖鏄敮涓€杩樺湪鎵ｅ垎鐨勯」銆?

**鏀瑰姩**锛歚REWARD_WEIGHTS` 鍏ㄩ儴璐熷€煎綊闆躲€?

| 閿?| 鏃?| 鏂?|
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

`test_reward_steps_are_non_negative` 鏂板鏂█锛歚REWARD_WEIGHTS` 涓嶅緱鍚礋鍊硷紝闃叉鍒囧洖 custom 妯″紡鏃堕潤榛樻仮澶嶈嚜鏉€鍔ㄦ満銆?

**鍓綔鐢?*锛歚repeat_action` 褰掗浂鍚庯紝鈥滆繛缁悓鏂瑰悜杞悜鈥濅笉鍐嶅彈鎯╃綒锛屽彧鍓╀笅鍔ㄤ綔鎺╃爜鐨勭‖闄愬埗锛堟渶澶氳繛缁?3 娆★級銆?

#### 閫嗚妫€鏌ユ彁鍓嶅埌鍩虹嚎涔嬪墠锛?026-11-28锛?

**闂**锛氬師鏉ラ€嗚妫€鏌ユ斁鍦?`if not self.seen_active:` 涔嬪悗锛岃€岃捣璺戝墠 `lap=2005` 璁?progress 涓?`None`锛岄偅涓€鍒嗘敮鐩存帴 `return`锛屼簬鏄仠鍦ㄨ捣璺戠嚎鍓嶉潰鏈濆弽鐨勮溅浼氬厛鎷垮埌涓€娆?`race_started`锛屾鏌ユ櫄涓€姝ユ墠鐢熸晥銆?

**鏀瑰姩**锛歚_update_reference` 鐨勬墽琛岄『搴忔敼涓猴細

1. `ended` 鏃╅€€
2. `previous is None` 鈫?baseline
3. 澶栭儴閲嶇疆锛坓eneration / frame 鍊掗€€ / track / time 鍊掗€€锛?
4. 鍚屼竴甯?
5. 姝ｅ紡瀹岃禌 / abort
6. `race_state` 鏈夋晥涓?`time` 鍓嶈繘锛堝惁鍒?`not_racing_or_timer_stopped`锛?
7. **閫嗚妫€鏌ワ紙鍙湅 `isGoingBackwards > 15`锛?* 鈫?鎻愬墠鍒版澶?
8. `progress is None` 涓庨娆″熀绾垮缓绔?
9. 鍏朵綑濂栧姳璁＄畻

**鏃ュ織**锛歅PO 閫愭鏃ュ織鏂板 `isGoingBackwards` 涓?`backwards_streak`锛屽€煎彇鑷?`info`锛屽嵆濂栧姳鍑芥暟瀹為檯鐪嬪埌鐨勫€硷紱鍙﹀姞 `clean_step`銆?

**鏂板娴嬭瘯** `test_backwards_before_baseline`锛?

- `lap=2005`銆乣time` 鍓嶈繘銆乣isGoingBackwards=16`銆乣speed=300` 鈫?鏈 `terminated=True`銆乣reason="backwards_terminated"`銆佸鍔辩瓑浜?offset銆?
- 鍚屾潯浠舵敼涓?`isGoingBackwards=8`銆乣speed=-240` 鈫?涓嶇粓姝紝`backwards_streak=0`锛堣蛋 `not_racing_or_timer_stopped`锛屽洜涓?prestart 鏃犺繘搴︼級銆?
- 宸插缓绔嬫瘮璧涚殑鍚屼竴瀵规儏鍐佃涓轰竴鑷淬€?

**鏈墽琛?*锛氭湰鐜浠嶆棤鎵ц鍏ュ彛銆?

#### 閫嗚婕忓垽涓庘€滃彧浼氬姞閫熲€濅慨澶嶏紙2026-11-28锛?

**涓€銆佽捣璺戝墠閫嗚鍒ゅ畾**

椤哄簭宸茬粡鏄細鏃╅€€ 鈫?baseline 鈫?澶栭儴閲嶇疆 鈫?鍚屽抚 鈫?瀹岃禌/abort 鈫?姣旇禌鐘舵€佷笌璁℃椂鍓嶈繘 鈫?**閫嗚妫€鏌?* 鈫?杩涘害涓庡熀绾裤€傞€嗚妫€鏌ョ幇鍦ㄨ鐩?`lap=2005` 涓庨娆¤鍒?`lap=0` 鐨勫喅绛栨锛宍backwards_streak` 鍙湪姝ゅ绱姞涓€娆°€?

鏂板璁板綍锛?

1. 鈥滆鏃跺仠姝⑩€濅粛璁?`not_racing_or_timer_stopped`銆?
2. **鈥滄瘮璧涘凡杩愯浣嗕粛鍦ㄧ瓑璧疯窇绾库€濇敼璁?`waiting_for_start_line`**锛屼笉鍐嶄笌鍓嶈€呮贩娣嗐€?
3. 鍥哄畾甯х幆澧冪殑 20 姝ュ厹搴曟敼鍚?`backwards_decision_budget`锛屽苟鍔?`fallback_truncation=True`锛屼笌濂栧姳灞傜殑 `backwards_terminated` 鍖哄垎銆?

**浜屻€佸彇娑堟棤杩涘害寰楀垎鏉ユ簮**

1. `REWARD_STEP_OFFSET` 2.0 鈫?**0.0**锛氭病鏈夋帹杩涚殑涓€姝ュ緱 0 鍒嗐€?
2. `REFERENCE_REWARD["clean_step"]` 1.0 鈫?**0.0**锛氣€滄湭鎾炲 + 鏈濆悜姝ｅ父 + 閫熷害闈炶礋鈥濆湪 cp=0 鐖鏃朵篃鎴愮珛锛屼笉鑳戒綔涓哄緱鍒嗘潵婧愩€備繚鐣欓敭鍚嶄互渚垮悗缁紑鍏炽€?
3. `REWARD_WEIGHTS["speed"]` 1.0 鈫?**0.0**锛氶€熷害姝ｅ鍔卞悓鏍峰彲琚洿绾跨埇琛屾寔缁鍙栥€?
4. 鏂板 `REFERENCE_REWARD["no_progress_seconds"] = 20.0`锛歳eference 妯″紡鎺ュ叆闀挎湡鏃犳柊杩涘害鎴柇銆?
   - 鎸夋ā鎷熷抚宸疮璁★紝涓嶆寜鍐崇瓥鏁帮紙0.2 s 涓?0.8 s 涓嶇瓑闀匡級銆?
   - 姣忔瓒呰繃鏈眬鍘嗗彶鏈€楂樻湁鏁堣繘搴﹀氨娓呴浂銆?
   - 瓒呮椂杩斿洖 `truncated=True`銆乣reason="no_progress_timeout"`锛屾部鐢ㄧ幇鏈夋湯鐘舵€?bootstrap銆?
5. 鏈姞鍏モ€滆繛缁姞閫?N 娆℃墸鍒嗏€濅箣绫荤殑瑙勫垯銆?

**涓夈€佹棩蹇?*

PPO 涓庤瘎浼伴€愭鏃ュ織鏂板锛歚isGoingBackwards`銆乣backwards_streak`銆乣race_state`銆乣components`锛堝叏閮ㄥ垎閲忥紝鍚粓姝㈡锛夈€乣fallback_truncation`銆乣legal_actions`銆乣free_decision`銆乣model_top_action`銆?

PPO 姣忓眬姹囨€绘柊澧烇細`free_decisions`銆乣free_accel_top`銆乣free_accel_top_ratio`銆乣reached_cp4`銆乣first_cp4_step`銆俙free_decision` 瀹氫箟涓衡€滈潪寮哄埗璧锋涓斿悎娉曞姩浣滃浜庝竴涓€濓紝鍙湁杩欎簺鍐崇瓥鑳藉弽鏄犵湡瀹為€夋嫨銆?

**鍥涖€佹祴璇?*

1. `test_backwards_before_baseline` 鎵╁睍锛歚lap=2005` + 鏂瑰悜 16/24 鈫?鍧囩珛鍗崇粓姝紱棣栨 `lap=0` 鍗抽€嗚 鈫?缁堟涓斾笉鏄?`race_started`锛涙柟鍚?8 + 璐熼€熷害 鈫?涓嶇粓姝紝reason 涓?`waiting_for_start_line`銆?
2. 鏂板 `test_reward_has_no_free_income`锛氬畨鍏ㄣ€乧p=0銆侀€熷害娉㈠姩鍦扮埇琛岃嫢骞叉锛屾瘡姝ュ鍔辨亽涓?0锛屽苟鍦ㄧ害 20 绉掓ā鎷熸椂闂村悗浠?`no_progress_timeout` 鎴柇銆?
3. 鏂板 `test_gate_credit_paid_once`锛氶娆¤繃 cp=4 鍙湪閭ｄ竴绗斿緱鍒嗭紝鍋滅暀涓庡弽澶嶈繘鍑哄潎涓?0銆?
4. 鍘熻法鍦堛€佸畬璧涖€佽绋嬫檵绾с€丳PO 姒傜巼姣旀祴璇曚繚鐣欍€?

**浜斻€佹湭瀹屾垚锛堥渶鐪熷疄鐜锛?*

1. 鐢ㄥ浐瀹氣€滃叏绋嬪彧鍔犻€熲€濆熀绾垮洖鏀撅紝纭绱杩涘害濂栧姳涓?0銆?
2. 鍙楅檺浜哄伐椹鹃┒鍥炴斁閫氳繃 cp=4銆?
3. 浠ユ柊鐩綍浠庨浂璁粌 500 / 1,000 / 5,000 姝ュ苟鍋氱‘瀹氭€ц瘎浼般€?

#### 璧疯窇绾垮鍔辨紡鍙戯紙2026-11-28锛?

**闂**锛歚_consume_start_reward()` 鍙湪 custom 鍒嗘敮琚皟鐢紝榛樿鐨?`_update_reference` 浠庢湭璋冪敤瀹冦€傝繃璧疯窇绾挎椂 `progress` 浠?`None` 鍙樻垚 `0`锛岃€?`reference_checkpoint_reward` 鍦?`progress <= best_progress` 鏃惰繑鍥?0锛屾墍浠?*杩囩嚎寰?0 鍒?*銆傝繖鏄?agent 蹇呴』瀛︿細鐨勭涓€涓姩浣滐紝鍗存病鏈変换浣曟搴︺€?

**鏀瑰姩**

1. `REFERENCE_REWARD` 鏂板 `"start": 200.0`锛氫粠 prestart 璇绘暟鍙樹负鏈夋晥 `lap=0, cp=0` 鏃朵竴娆℃€у彂鏀俱€傚皬浜庡崟闂?800锛岄噸澶嶈繃绾挎棤娉曞埛鍒嗐€?
2. `_consume_start_reward(forward, amount=None)` 鏀寔浼犲叆鏁板€硷紝custom 浠嶇敤 `REWARD_WEIGHTS["start"]`銆?
3. `_update_reference` 鍦ㄨ绠楄繘搴﹀鍔变箣鍓嶆秷璐瑰畠锛屽苟娓呴浂 `no_progress_seconds`锛堣繃绾垮睘浜庣湡姝ｇ殑杩涘害浜嬩欢锛夈€?
4. 浠嶉渶鏂瑰悜姝ｅ父鎵嶅彂鏀撅紝`pending_start` 鍙湪瀛樺湪 prestart 璇绘暟鏃剁疆浣嶏紝鐩存帴浠?`lap=0` 寮€濮嬬殑鍥炲悎涓嶅彂鏀俱€?

**娴嬭瘯**

- `test_reward_has_no_free_income`锛氳繃绾跨涓€姝ュ緱 200锛岀浜屾杩囩嚎寰?0锛屼箣鍚庣埇琛屾瘡姝ヤ粛鏄?0 骞?20 绉掕秴鏃躲€?
- `test_gate_credit_paid_once`锛氬厛娑堣垂璧疯窇濂栧姳锛屽啀鍗曠嫭楠岃瘉 cp=4 鍙涓€娆°€?

**娉ㄦ剰**锛歚start=200` 涓庡崟闂?800 鐨勬瘮渚嬫槸鎴戦€夌殑锛屼笉鏄祴鍑烘潵鐨勩€傝嫢鍙戠幇绛栫暐鍙弽澶嶅啿绾夸笉璧拌繙锛岄檷浣庤鍊笺€?

#### 鍙嶅悜鎯╃綒 -100 涓庢椂闂寸綒 -0.01锛?026-11-28锛?

**鏀瑰姩**

1. `BACKWARDS_TERMINATION_PENALTY` 0.0 鈫?**-100.0**銆傛柟鍚戦敊璇粓姝㈡椂锛岄櫎浜嗙粓姝㈡湰韬紝鍐嶆墸 100銆傝繖鏄敮涓€瓒冲澶х殑璐熷€硷細璁┾€滄帀澶磋嚜鏉€鈥濇垚涓烘渶鍧忕粨鏋滐紝鑰屼笉鏄€冮伩鎯╃綒鐨勫嚭鍙ｃ€?
2. `REFERENCE_REWARD["time"]` 0.0 鈫?**-0.01**锛宍time_fast` 鈫?**-0.005**銆?

**椤哄甫淇**锛氭椂闂寸綒鍘熸湰鍙湪 `race_state == 115`锛圱ime Trial锛夎Е鍙戙€傚綋鍓嶄换鍔℃槸 Race 妯″紡 `113`锛屾墍浠ヨ繖椤逛粠鏈敓鏁堬紝鍙敼鏁板€肩瓑浜庢病鏀广€傚凡鏀逛负 `race_state in ACTIVE_RACE_STATES`锛岃鐩?113/115/81銆?

**娴嬭瘯璋冩暣**

1. `test_backwards_termination` / `test_backwards_before_baseline`锛氱粓姝㈠鍔辨湡鏈涙敼涓?`-100 + offset = -100`銆?
2. `test_reward_has_no_free_income`锛氫笉鍐嶈姹傗€滄棤浠讳綍璐熷€尖€濓紝鏀逛负鈥滃彧鏈夋椂闂撮」鍙互涓鸿礋锛屼笖澶т簬 -0.1鈥濓紱鐖姝ユ柇瑷€ `reward <= 0`锛岀疮璁?`total` 鍦?`(-5, 0]` 鍐呫€?
3. `test_gate_credit_paid_once`锛氶噸澶嶈繘鍑哄彧鏂█鈥滀笉鍐嶆湁姝ｆ敹鐩娾€濓紝鍏佽鏋佸皬鏃堕棿璐熷€笺€?

**鐜板湪鐨勫緱鍒嗚〃**

| 浜嬩欢 | 鍒嗘暟 |
|---|---|
| 杩囪捣璺戠嚎锛堜竴娆℃€э級 | +200 |
| 杩囦竴涓棬 | +800 |
| 杩囦竴鍦?| +1600 |
| 瀹岃禌 | +24000 |
| 姣?50 娓告垙鏃堕棿鍗曚綅 | -0.01 |
| 鏂瑰悜閿欒缁堟 | **-100** |
| 鍏朵粬 | 0 |

**鏈墽琛?*锛氭湰鐜浠嶆棤鎵ц鍏ュ彛銆?

#### 璇剧▼杈炬爣濂栧姳涓庢棩蹇椾竴鑷存€э紙2026-11-28锛?

**闂锛堜袱灞傦級**

1. 杩?cp=4 绔嬪嵆缁堟鏄鐨勶紙璇剧▼璁捐锛夛紝浣嗛偅涓€姝ュ彧鎶?`CURRICULUM_TARGET_REWARD` 鍔犺繘浜?`reward`锛?*娌℃湁鍔犺繘 `components`**锛屾墍浠ユ寜 components 鏍稿鏃剁湅涓嶅埌杩欑瑪鍒嗐€?
2. 鍘熷€?`20.0` 鐩稿鍗曢棬 800 澶皬锛岀瓥鐣ユ棤娉曞尯鍒嗗畠涓庡櫔澹般€?

**鏀瑰姩**

1. `CURRICULUM_TARGET_REWARD` 20.0 鈫?**500.0**銆傝揪鏍囨槸鏁撮樁娈电殑鐩爣锛岄噺绾у彇鍗曢棬鐨勪竴鍗婁互涓娿€?
2. 涓変釜鍚庣锛坄fixed_mgba_env.py`銆乣enviroment.py`銆乣retro_env.py`锛夊湪杈炬爣鍒嗘敮閮芥妸璇ュ€煎啓鍏?`components["curriculum"]`锛屽苟淇濈暀 `curriculum_reward`銆?
3. 鎭㈠鈥滅粓姝㈡ component 涔嬪拰 == reward鈥濊繖涓笉鍙樺紡銆?

**鐜板湪杩?cp=4 閭ｄ竴姝ョ殑寰楀垎**

| 鍒嗛噺 | 鍊?|
|---|---|
| `progress`锛堥棬濂栧姳锛?| 800 |
| `curriculum`锛堣揪鏍囷級 | 500 |
| 鍚堣 | 1300 |

**鏈墽琛?*锛氭棤鎵ц鍏ュ彛锛屾湭杩愯銆俙curriculum` 鏄幆澧冨眰鍔犵殑锛岀幇鏈夌绾挎祴璇曚笉瑕嗙洊鐜灞傦紝闇€鐢ㄧ湡瀹炴棩蹇楁牳瀵?`sum(components) == reward`銆?

#### 杞悜鏃堕暱鍑忓崐 0.6 鈫?0.3锛?026-11-28锛?

**瀹炴祴渚濇嵁**锛坄ppo_train` 鏃ュ織锛?3 灞€ `backwards_terminated` 涓彲鍥炴湡鐨?18 娆★級锛?

- 鍓嶄竴姝ュ姩浣滐細`turn_left` / `turn_right` 鍏?11 娆★紝`accelerate` 2 娆★紝`reverse_left_turn` 2 娆°€?
- 鍓嶄竴姝?`isGoingBackwards` 鍏ㄩ儴涓?**0**锛堟湞鍚戜粛姝ｅ父锛夈€?
- 鍓嶄竴姝ラ€熷害鍒嗗竷 92鈥?42銆?

缁撹锛氫笉鏄挒澧欐墦杞紝鏄?*涓€娆?0.6 绉掕浆鍚戠洿鎺ヨ浆杩囧ご**锛屾妸杞﹀紑鎴愬弽鍚戙€?

**鏀瑰姩**

1. `FIXED_ACTION_DURATIONS` 鍥涚杞悜 0.6 鈫?**0.3**锛坄ACCELERATE` 浠?0.8锛岃浆鍚戝悗鍔犻€熶粛 0.2锛夈€?
2. `ACTION_DURATION_RULE_VERSION` 2 鈫?**3**锛屾棫 checkpoint 鍦ㄧ画璁拰璇勪及鏃朵細琚嫆缁濄€?
3. 甯ф暟锛氳浆鍚?`18`锛屽姞閫?`48`锛岃浆鍚戝悗鍔犻€?`12`銆?
4. `rl_review_test.py` 鐨勬椂闀跨敤渚嬫敼涓轰粠閰嶇疆鎺ㄥ锛屼笉鍐嶇‖缂栫爜 0.6/36銆?

**鍙屽姩浣滄贩鍚堣瘎浼帮細宸叉寜鐢ㄦ埛瑕佹眰鎾ゅ洖**

鏇剧煭鏆傚疄鐜?`--blend-top2` / `--blend-coeff` 浠ュ強涓変釜鍚庣鐨?`duration_scale` 鍙傛暟锛屽凡鍏ㄩ儴鍒犻櫎锛岃瘎浼板洖鍒扮函 argmax銆?

**鏈墽琛?*锛氭棤鎵ц鍏ュ彛銆?

#### `BACKWARDS_TERMINATION_GRACE` 1 鈫?3锛?026-11-28锛?

**渚濇嵁**锛?8 娆″彲鍥炴函鐨?`backwards_terminated` 涓紝鍓嶄竴姝ユ槸鏅€氳浆鍚戠殑 11 娆°€佸€掕溅鍙嶆墦 2 娆★紙鍏朵腑涓€娆￠€熷害宸蹭负 -240锛夛紝鑰屽墠涓€姝?`isGoingBackwards` **鍏ㄩ儴涓?0**銆傝鏄?`isGoingBackwards` 鍦ㄦ€ヨ浆鍜屽€掕溅鏃朵細鐬椂璺冲埌 16/24锛屽崟甯т笉瓒充互璇佹槑杞︾湡鐨勫紑鍙嶄簡銆?

**鏀瑰姩**

1. `BACKWARDS_TERMINATION_GRACE` 1 鈫?**3**銆傝繛缁?3 娆″喅绛栵紙绾?1鈥? 绉掞級涓哄弽鍚戞墠缁堟锛涘崟甯ф姈鍔ㄤ笉鍐嶈嚧姝汇€?
2. 缁堟鏉′欢鏈韩涓嶅彉锛氬彧鐪?`isGoingBackwards > 15`锛屼笉鐪嬮€熷害銆?
3. `-100` 缁堟鎯╃綒涓嶅彉锛屽彧鍦ㄧ湡姝ｇ粓姝㈤偅姝ュ彂鏀句竴娆°€?
4. 娴嬭瘯鏀逛负鎸?`grace` 寰幆锛氬墠缃殑 `grace-1` 姝ュ繀椤诲瓨娲讳笖 `backwards_streak` 閫掑锛岀 `grace` 姝ユ墠缁堟锛涙柊澧炩€滃崟甯у弽鍚戜笉缁堟鈥濅笌鈥滄仮澶嶆鍚戞竻闆?streak鈥濅袱渚嬨€?

**棰勬湡**锛氬€掕溅鍔ㄤ綔涓嶅啀蹇呭畾鑷潃锛屾櫘閫氳浆鍚戠殑鐬椂鎶栧姩涓嶅啀缁撴潫鍥炲悎锛屽洖鍚堟鏁板簲鏄庢樉鍙橀暱銆?

**浠嶅緟瑙ｅ喅**锛歚free_accel_ratio = 1.0` 鐨勬牴鍥犳槸璁粌涓嚑涔庢病鏈夎繃闂ㄦ牱鏈紝闇€绛夊弽鍚戣嚧姝荤巼闄嶄笅鏉ュ悗閲嶆祴銆?

#### 瑙傛祴澧炲姞鏍囬噺杈撳叆锛?026-11-28锛?

**渚濇嵁**锛氱敤鎴蜂汉宸ラ獙璇佺‘璁わ紝鐢?agent 鍚屾牱鐨勪簲涓姩浣溿€?.3 绉掕浆鍚戝彲浠ユ甯歌繃寮€傛墍浠ュ姩浣滄帴鍙ｆ病闂锛岀摱棰堝湪**妯″瀷鐪嬩笉鍒伴€熷害鍜岃繘搴?*锛氬崟甯х伆搴﹀浘閲岄潤姝㈠拰 800 閫熷害鍑犱箮涓€鏍凤紝`max_frames` 杩樹涪鎺変簡甯ч棿椤哄簭銆?

**鏂板 6 缁存爣閲?*锛坄config.OBSERVATION_FEATURE_NAMES`锛?

| 缁村害 | 褰掍竴鍖?|
|---|---|
| `speed` | 鏈夌鍙烽€熷害 / 1200锛屾埅鍒?[-1, 2] |
| `heading` | `isGoingBackwards` / 24 |
| `progress` | 闂ㄨ繘搴?/ 87 |
| `lap` | 鍦堟暟 / 3锛坧restart 鐨?2005 瑙嗕负 0锛?|
| `time` | 娓告垙璁℃椂 / 18000 |
| `no_progress` | 鍋滄粸绉掓暟 / 20 |

**鏀瑰姩**

1. `config.py`锛歚OBSERVATION_FEATURE_NAMES`銆乣OBSERVATION_FEATURE_DIM = 6`銆乣SPEED_NORM`銆乣TIME_NORM`銆乣MAX_RACE_PROGRESS = 87`銆?
2. `observation.py`锛歚observation_features(state, progress, no_progress_seconds)`銆?
3. `reward.py`锛歚RewardCalculator.features(state)`锛岀洿鎺ヨ鑷繁鐨?tracker 涓庡仠婊炶鏃躲€?
4. `ppo_agent.py`锛?
   - `PPOActorCritic` 鏂板 `feature_dim`锛宍shared` 绗竴灞傝緭鍏ュ搴?= 瑙嗚 + 鍔ㄤ綔鍘嗗彶 + 6銆?
   - `forward` / `separate_logits` / `evaluate_actions` 鏂板 `features` 鍙傛暟銆?
   - `PPORolloutBuffer` 瀛?`features`锛宍tensors()` 涓€骞惰繑鍥炪€?
   - `act` / `value` / `store` 鏂板 `features`銆?
   - checkpoint 鍐欏叆 `observation_feature_dim` 涓庡悕绉帮紱灏哄涓嶅尮閰嶆椂鎶ラ敊鑰岄潪闈欓粯杩愯銆?
5. 涓変釜鍚庣 `reset()` 璁剧疆 `last_features`锛宍step()` 鍐欏叆 `info["features"]`銆?
6. `train_ppo.py` / `evaluate_ppo.py` 鍦ㄦ瘡涓喅绛栦紶 `features`锛涚画璁笌璇勪及鏍￠獙鐗瑰緛缁村害銆?
7. `ppo_test.py` 鐨勬棫 checkpoint 鎵╃淮鍒囩墖鍚屾鍑忓幓 `feature_dim`銆?

**鏂板娴嬭瘯**

- `test_observation_features`锛氶€熷害銆佹湞鍚戙€佽繘搴︺€乸restart 鍦堟暟銆佸仠婊炲垎鍧囨纭紪鐮併€?
- `test_ppo_uses_features`锛氫笉鍚屾爣閲忚緭鍏ヤ細鏀瑰彉鍔ㄤ綔鍒嗗竷锛涚紦鍐插尯鑳藉瓨鍥炲悓涓€鍚戦噺銆?

**褰卞搷**锛氱綉缁滈灞傚搴﹀彉鍖栵紝**鎵€鏈夋棫 PPO checkpoint 涓嶅彲缁**锛屽繀椤讳粠闆躲€侱QN 鐨?`QNetwork` 鏈鏈敼銆?

#### 鎾炲鏀逛负 -5锛?026-11-28锛?

**璇婃柇鏁版嵁**锛?6 娆?`backwards_terminated` 涓紝鍓?3 姝ュ唴鍙戠敓杩囨挒澧欑殑鏈?**13 娆?*锛屽嘲鍊奸€熷害闆嗕腑鍦?80鈥?00锛堜粎涓€娆?554锛夈€備綆閫熻创澧?鈫?鎾炲 鈫?鎵撴粦鎺夊ご 鈫?鍙嶅悜缁堟銆?

**鏍瑰洜**锛氫负鈥滃叏姝ｅ鍔扁€濇妸 `wall` 鍜?`clean_step` 閮借鎴?0 鍚庯紝鎾炲瀹屽叏鍏嶈垂銆傜瓥鐣ュ彧鐭ラ亾鈥滃埆鍙嶅悜鈥濓紝涓嶇煡閬撯€滄挒澧欎細瀵煎悜鍙嶅悜鈥濄€?

**鏀瑰姩**

- `REFERENCE_REWARD["wall"]` 0.0 鈫?**-5.0**銆傛瘡鍙戠敓涓€娆℃柊鐨勭鎾炰笂鍗囨部鎵?5 鍒嗭紝**涓嶇粓姝㈠洖鍚?*銆?
- 淇濈暀 `clean_step = 0.0`锛氭敼涓烘鍊间細璁╁師鍦扮埇琛屼篃寰楀垎锛岃繚鑳屸€滄棤杩涘害涓嶅緱鍒嗏€濆師鍒欍€?
- 鏇剧煭鏆傝€冭檻 `TERMINATE_ON_WALL`锛屽凡鎾ゅ洖銆?

**閲忕骇鍏崇郴**锛氭挒澧?-5锛屽弽鍚戠粓姝?-100锛屽崟闂?+560銆傛墍浠モ€滄挒澧欌€濇瘮鈥滃弽鍚戔€濊交寰楀锛屼笉浼氳瀵肩瓥鐣ヤ富鍔ㄦ挒澧欎簡缁撳洖鍚堚€斺€旀挒澧欐湰鏉ュ氨涓嶇粨鏉熷洖鍚堛€?

**鏂板娴嬭瘯** `test_wall_costs_five_per_collision`锛氶娆′笂鍗囨部 -5锛屾寔缁帴瑙︿笉鍐嶆墸锛宍terminated=False`銆?

**宸茬煡闄愬埗**锛歚reference_wall_event` 浠嶈姹?`boosting == 0` 涓旈€熷害 < 600锛屼袱鑰呭悓鏃舵垚绔嬫墠璁′负涓€娆＄鎾炪€傞珮閫熸挒澧欏彲鑳芥紡璁°€?

#### `GRACE` 3 鈫?10锛屽苟鍋滄 500 姝ュ惊鐜紙2026-11-28锛?

**鏁版嵁**锛氭挒澧欐墸鍒嗙敓鏁堝悗锛坄wall_events = 49`锛岀害 2.5 娆?灞€锛夛紝`backwards_terminated` 浠嶄负 20/21锛宍max_progress = 0`锛宍mean_steps = 23.8`銆?

**涓や釜缁撹**

1. **鎵ｅ垎涓嶆槸鐡堕锛屾仮澶嶆椂闂存墠鏄€?* 16 娆″弽鍚戠粓姝腑 13 娆″墠 3 姝ュ唴鎾炲銆傛挒澧欏悗杞︿細鎵撴粦锛屾妸杞﹀ご杞洖璧涢亾闇€瑕佸浜?3 涓喅绛栵紝鑰?`grace=3` 鍦ㄦ仮澶嶅畬鎴愬墠灏辩粨鏉熶簡鍥炲悎銆?
2. **500 姝ヤ笉瓒充互鍒ゆ柇瀛︿範銆?* 500 姝?= 4 娆?rollout 鏇存柊 鈮?64 涓搴︽銆傝缁冩棩蹇?`entropy=1.055`锛堜簲涓悎娉曞姩浣滄渶澶х喌 `ln(5)=1.61`锛夛紝绛栫暐浠嶆帴杩戝潎鍖€闅忔満銆?

**鏀瑰姩**

- `BACKWARDS_TERMINATION_GRACE` 3 鈫?**10**锛堢害 3鈥? 绉掕繛缁弽鍚戯級銆備粛鍙湅 `isGoingBackwards > 15`锛屼笉鐪嬮€熷害銆?
- 鎾炲 -5 淇濈暀涓嶅彉銆?

**涓嬩竴杞缁冩敼鐢?5,000 姝?*锛岃€屼笉鏄?500銆傜悊鐢憋細5,000 姝?鈮?39 娆?rollout 鏇存柊 鈮?620 涓搴︽锛屾墠鍒氳繘鍏ヨ兘鐪嬪嚭瓒嬪娍鐨勯噺绾с€?

#### 5000 姝ョ粨鏋滀笌缃戠粶瀹归噺璇婃柇锛?026-11-28锛?

**5,000 姝ョ粨鏋?*锛坄ppo_grace10_5k`锛?

| 鎸囨爣 | 500 姝?| 5,000 姝?|
|---|---|---|
| episodes | 20 | 171 |
| `target_cp_reached` | 1 | **11** |
| `no_progress_timeout` | 1鈥? | 57 |
| `backwards_terminated` | 20/21 | 102/171 |
| entropy | 1.055 骞?| 1.163 鈫?**0.919** |
| `max_progress` | 4 | 4 |

entropy 涓嬮檷銆乧p=4 杈炬垚娆℃暟涓婂崌锛岃鏄庢搴︾‘瀹炲湪鎺ㄧ瓥鐣ャ€?

**浣嗙‘瀹氭€х瓥鐣ヤ粛 100% 鍔犻€熴€?*

**鏍瑰洜锛氬弬鏁伴噺涓庢牱鏈噺閿欓厤**

```
Conv(1鈫?2,8,4)  160脳240 鈫?39脳59脳32
Conv(32鈫?4,4,2)         鈫?18脳28脳64
Conv(64鈫?4,3,1)         鈫?16脳26脳64
Flatten                 鈫?26,624
Linear(26624+18+6 鈫?512) 鈫?13.6M 鍙傛暟
```

**1360 涓囧弬鏁帮紝5000 涓?transition銆?* 鍦ㄨ繖涓瘮渚嬩笅缃戠粶鍙兘鎷熷悎涓€涓笌鐘舵€佹棤鍏崇殑鍔ㄤ綔鍋忕疆锛宎rgmax 姘歌繙涓嶄細鎹㈠姩浣溿€傝繖瑙ｉ噴浜嗕负浠€涔堝姞閫熷害杈撳叆銆佹敼鍏疆濂栧姳閮芥病鏈夋敼鍙?鈥滄案杩滃姞閫熲€濄€?

**鏀瑰姩**

`PPOActorCritic.features` 鍦?Flatten 鍓嶅姞 `AdaptiveAvgPool2d((6, 8))`锛?

- 灞曞钩缁村害 26,624 鈫?**3,072**
- 棣栧眰鍙傛暟 13.6M 鈫?**绾?1.6M**锛堥檷 8.5 鍊嶏級
- 淇濈暀绮楃矑搴︾┖闂村竷灞€

**褰卞搷**锛氭墍鏈夋棫 checkpoint 涓嶅彲鍔犺浇锛堝昂瀵告牎楠屼細鎶ラ敊锛夛紝蹇呴』浠庨浂銆?

**鏈敼**锛欴QN 鐨?`QNetwork` 鏄悓鏍风殑缁撴瀯锛屽瓨鍦ㄥ悓鏍烽棶棰橈紝寰呯‘璁ゅ悗鍐嶆敼銆?

**鍚炲悙闄愬埗**锛歚loop_hz 鈮?1.05`锛屽嵆姣忓喅绛栫害 1 绉掋€?0,000 姝ョ害闇€ 8 灏忔椂銆備富鍥犳槸姣忔閮借 mGBA 鍐欎竴寮?PNG 鎴浘銆?

## 2026-12-09锝淲orkspace agent 浜ゆ帴锛氬湪绗簩鍙扮數鑴戝锟?v8 锟?Stage 4 Combined

**鐘舵€侊細宸叉湰鏈烘墽琛岋紙鏇夸唬璧风偣锛夛拷?* 鏈疆浜や粯锟?Windows/mGBA 鐨勪袱缁勯厤瀵瑰洖鏀撅紝鍏卞洓灞€锛氣憼 鍚屼竴璧风偣鐨勬甯镐笁鍦堬紝锟?鍚屼竴鑷姩鎵板姩妗堜緥銆傛瘡缁勯兘锟?v8 锟?Combined銆傚師鏈哄彈鎺ц捣鐐瑰瓨妗ｄ笌閫愬眬鏃ュ織涓嶅彲寰楋紝鏈満浣跨敤鏈湴 `mgba_start.state`锛圫HA-256 `a1d532bb88a45db71981f751734fa6823b575262fb7ce2a2ab34b25f279ec5db`锛変綔涓烘浛浠ｈ捣鐐癸紝缁撹闄愬畾涓烘湰鏈哄悓璧风偣瀵规瘮銆傝瘉鎹牴鐩綍锛歚E:\exchange-epfl\Machine_Learning\cross_pc_repro\Project2\SupervisedLearning\log\cross_pc\20261209_181656`锟?

### 1. 鐢ㄥ摢浠戒唬鐮併€佸摢涓や釜妯″瀷

- 璇勪及鍏ュ彛锟?`Project2/SupervisedLearning/baseline_eval.py`銆備娇鐢ㄧ粍鍐呬粨锟?`post-train` 鍒嗘敮鐨勫浐瀹氭彁锟?`0e96bf8e33749433b88550903620fd87976540dd`銆傚綋鍓嶉」鐩缂鸿鍏ュ彛锛屽彟寤虹嫭绔嬫鍑虹洰褰曪紝浠庡浐瀹氭彁浜よ繍琛屻€備繚鐣欏師宸ヤ綔鍖虹殑绗旇銆佸瓨妗ｅ拰 v8銆傚凡锟?`drive.py` 閫傚悎瑙傜湅椹鹃┒锛涢厤瀵硅瘎鍒嗕娇鐢ㄤ笂杩拌瘎浼板叆鍙ｏ拷?
- 鍦ㄧ嫭绔嬫鍑虹殑 `Project2/SupervisedLearning/` 涓繍锟?`python baseline_eval.py --help`锛屽苟锟?`Get-FileHash -Algorithm SHA256 .\checkpoints\bc_model_v8.pt, .\checkpoints\bc_stage4_combined.pt` 鏍稿涓嬭〃銆傚妫€鍑烘枃浠朵负 LFS 鎸囬拡鎴栨牎楠屼笉绗︼紝鍏堝彇寰楀疄闄呮潈閲嶏拷?
- [鍥哄畾鎻愪氦](https://github.com/epfl-thl2/MLproject2026-FSD-Full-Self-Drifting/tree/0e96bf8e33749433b88550903620fd87976540dd) 路 [Stage 4 鏈€缁堟姤鍛奭(https://github.com/epfl-thl2/MLproject2026-FSD-Full-Self-Drifting/blob/0e96bf8e33749433b88550903620fd87976540dd/Project2/SupervisedLearning/stage4/FINAL_REPORT.md) 路 [閰嶅鍙ｅ緞瀹わ拷锟絔(https://github.com/epfl-thl2/MLproject2026-FSD-Full-Self-Drifting/blob/0e96bf8e33749433b88550903620fd87976540dd/Project2/SupervisedLearning/stage4/COMPARABILITY_AUDIT.md)

| 妯″瀷 | 鏂囦欢锟?| SHA-256 |
|---|---|---|
| 鍩虹嚎 | `bc_model_v8.pt` | `ed4c825717eb4d4d89a6475abe4d0dfc28a392e8d4e850255db68ebda114726d` |
| 绾犲亸鍊欙拷?| `bc_stage4_combined.pt` | `20fd665ab1966ba9f6b1667c08c6b8eeca7e09493b05c6e820661bc44e9f3fc2` |

**缁勫憳鎶ュ憡锛屼粎渚涘鐓э拷?* 鐩稿悓 20 涓棤鎵板姩璧风偣锛屼袱妯″瀷锟?20/20 姝ｅ紡瀹岃禌锛岀敤鏃朵腑浣嶆暟鍒嗗埆锟?235.5 绉掑拰 158.1 绉掞紝Combined 锟?19 涓捣鐐规洿蹇紝涓よ€呭悕娆″潎鏄剧ず锟?8銆傚皝瀛樻祴璇曚腑鍙屾柟鍧囧彲璇勫垎锟?3 渚嬶紝v8 鎭㈠ 0/3锛孋ombined 鎭㈠ 3/3銆傚崟鏈哄洓灞€鍙楠屾寚瀹氭渚嬭兘鍚﹂噸鐜帮紱涓嶈姹傛甯稿崟灞€璺戝嚭涓婅堪涓綅鏁帮拷?

### 2. 寮€璺戝墠閿佸畾璧风偣鍜屾锟?

- **姝ｅ父锟?*锛氾拷?Peach Circuit銆丷ace 妯″紡銆佷笁鍦堛€佸浐瀹氳捣鐐广€備紭鍏堥噰鐢ㄧ粍鍛樺師濮嬫甯歌瘎浼扮殑涓€浠借捣鐐瑰瓨妗ｅ強锟?SHA-256銆傝嫢鍙兘浣跨敤鏈満鏍囧噯瀛樻。锛岃褰曞叾鍝堝笇锛岀粨璁洪檺瀹氫负鈥滄湰鏈哄悓璧风偣瀵规瘮鈥濓拷?
- **鎵板姩锟?*锛氫紭鍏堟牳锟?`test_right_a_18_f5400`銆傚浐瀹氭彁浜よ嚜甯︾殑 `evaluation_cases_stage1_4.json` 灏嗗叾瀹氫箟涓虹浉瀵规仮澶嶅瓨妗ｇ殑锟?5400 甯ф敞锟?`Right+A`锛坢ask 17锛夛紝鎸佺画 18 甯с€傝浠庣粍鍛樺師濮嬮€愬眬 manifest銆乻ummary 鎴栨棩蹇楁壘锟?*璇ヤ緥涓ゆā鍨嬪悇鑷粨鏋溿€佸疄闄呰捣鐐瑰瓨妗ｅ強鍝堝笇銆佹渚嬮厤缃€佹牎鍑嗘枃浠跺強杩愯鍙傛暟**銆傛姤鍛婁腑缁欏嚭锟?Combined 鎭㈠鏃堕棿锟?113 甯э紝鍙綔鏍稿銆傝嫢瀹為檯灏佸瓨閰嶇疆涓庝粨搴撶ず渚嬩笉鍚岋紝浣跨敤鍘熻瘎浼伴厤缃拷?
- 鍥哄畾鎻愪氦鍙妗堜緥瀹氫箟鍙婃牎鍑嗘枃浠讹紱鍙楁帶璧风偣鐨勪簩杩涘埗瀛樻。鍜岄€愬眬鍘熷鏃ュ織闇€鍦ㄦ湰鍦版垨缁勫唴鍙栧緱銆傜己鍘熷鏉愭枡鏃讹紝鍏堝畬鎴愭甯哥粍锛涙壈鍔ㄧ粍涔熷彲鍦ㄥ悓涓€鏈湴瀛樻。鍋氫袱妯″瀷閰嶅锛屼絾搴旀爣璁颁负鈥滄浛浠ｈ捣鐐光€濓紝淇濈暀绮撅拷澶嶇幇鐨勭己椤广€傝嫢鏀归€夊埆渚嬶紝搴斿厛鏍规嵁鍘熷鏃ュ織纭瀹冨睘浜庘€渧8 澶辫触锟?Combined 鎴愬姛鈥濓紝骞惰褰曢€変緥渚濇嵁锟?
- 璁板綍 Windows銆丳ython/PyTorch銆乵GBA 鐗堟湰銆佽澶囥€佷唬鐮佹彁浜ゃ€佽禌锟?妯″紡銆佸瓨妗ｅ搱甯屽強妗堜緥/鏍″噯鏂囦欢鍝堝笇銆傜粺涓€瑙ｇ爜锟?.3 绉掕浆鍚戦檺鍒躲€佹ˉ鎺ョ鍙ｅ拰缁堟/璇勫垎閰嶇疆銆備娇鐢ㄩ」鐩凡鏈夊彲锟?ROM 锟?mGBA锛涙瘡灞€閲嶆柊鍔犺浇璇ョ粍鍚屼竴瀛樻。锛屼粠鐩稿悓杈圭晫寮€濮嬶紝涓ゆā鍨嬮『搴忚繍琛屻€傛壈鍔ㄩ€氳繃妗堜緥鑴氭湰娉ㄥ叆锟?

### 3. 鎵ц鍥涘眬锛圥owerShell锟?

浠庡浐瀹氭彁浜ょ殑 `Project2/SupervisedLearning/` 杩愯銆傚厛鎶婁笅闈袱鏉″瓨妗ｈ矾寰勬敼鎴愮 2 鑺傛牳瀹炵殑瀹為檯浣嶇疆锛涜嫢鏈夊師濮嬫锟?鏍″噯鏂囦欢锛屽悓鏍锋浛鎹㈠搴旇矾寰勩€傜ず渚嬩娇锟?CUDA锛岃嫢鏈満锟?CPU锛屼袱妯″瀷閮界敤 CPU 骞惰褰曘€傛瘡娆￠噸鏂版墽琛岃繖涓€鎵规椂浣跨敤鏂扮殑鎵规鐩綍锛屼繚鐣欐鍓嶅け璐ョ殑灏濊瘯锟?

```powershell
$normalState = (Resolve-Path '姝ｅ父缁勫疄闄呰捣锟?state' -ErrorAction Stop).Path
$caseState = (Resolve-Path '鎵板姩缁勫疄闄呰捣锟?state' -ErrorAction Stop).Path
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

閫愭潯杩愯骞舵鏌ヨ緭鍑恒€俉indows 鎸夊叆鍙ｆ彁绀哄姞杞芥湰娆＄敓鎴愮殑 mGBA Lua 妗ユ帴锛岋拷璁ゆā鎷熷櫒鍦ㄨ繍琛屻€佸彲浠ヤ粠鎸囧畾瀛樻。澶嶄綅锛涜嫢妗堜緥 JSON 鑷甫 `state_path`锛屽叆鍙ｄ細浼樺厛浣跨敤瀹冿紝椤绘牳锟?*鏈€缁堣繍锟?manifest 鐨勫瓨妗ｅ搱锟?*銆傛ˉ鎺ヤ腑鏂垨澶嶄綅澶辫触鏃讹紝淇濈暀閿欒鏃ュ織锛屼慨澶嶅悗浠ユ柊 run ID 閲嶈窇鍙楀奖鍝嶅眬锟?

### 4. 濡備綍楠屾敹鍜屽洖锟?

- **姝ｅ父椹鹃┒**锛氫繚瀛樻瘡灞€ summary銆佷簨浠舵棩蹇楀拰缁撶畻鐢婚潰锛涜褰曟寮忓畬璧涗俊鍙枫€佹父鎴忓唴鐢ㄦ椂銆佸師濮嬪悕娆帮拷锟芥崲绠楀悕娆″拰 HUD/缁撶畻鍚嶆銆傚皢 `lap=3` 涓庢寮忕粨绠楀垎寮€璁板綍銆傝繃鍘讳汉宸ョ湅鍒扮殑绗簲鍚嶄笌鎶ュ憡鐨勭鍏悕鍧囬渶鐢ㄦ湰娆＄敾闈㈡牳瀵癸紱鑻ヨ鏁颁笉涓€鑷达紝鍚屾椂淇濈暀涓ょ璇绘暟銆傛父鎴忚鏃跺拰绋嬪簭澧欓挓鏃堕棿鍒嗗垪锟?
- **绾犲亸**锛氳褰曟锟?ID銆佽锟?瀹為檯娉ㄥ叆甯с€佸疄闄呮寔缁抚鏁般€侀噴鏀惧抚銆佹槸鍚﹀彲璇勫垎銆佹仮澶嶅垽瀹氫笌鎭㈠鑰楁椂锛堝抚锛夈€佷笅涓€閬撻棬鍜屾渶缁堝畬璧涖€傛部鐢ㄥ師妗堜緥鐨勫垽瀹氱獥鍙ｃ€佸湴褰㈠強杩囬棬瑙勫垯銆備繚鐣欎粠娉ㄥ叆鍓嶅埌鎭㈠/瓒呮椂鐨勬埅鍥炬垨鐗囨銆傛湭瑙﹀彂銆佸凡瑙﹀彂浣嗕笉鍙瘎鍒嗐€佸彲璇勫垎澶辫触銆佹垚鍔熷垎鍒褰曪紱鏈€缁堝畬璧涗笉鑳芥浛浠ｆ仮澶嶆垚鍔燂拷?
- **浜や粯**锛氬湪鏈妭琛ㄥ唴濉洓琛屾湰鏈虹粨鏋滐紝閾炬帴鍒版瘡灞€ manifest銆乻ummary銆佷簨浠舵棩蹇椾笌鎴浘鎵€鍦ㄧ洰褰曪紱鍙﹁鎵ц鏃ユ湡銆佽澶囥€佸疄闄呭懡浠ゃ€佸瓨妗ｆ槸鍚︿笌鍘熸満鍚屽搱甯屽強浠讳綍閰嶇疆宸紓銆備袱妯″瀷璧风偣涓嶅悓鎴栧彧鏈変竴鏂瑰彲璇勫垎鏃讹紝璇ョ粍姣旇緝璁颁负鈥滄棤娉曞垽瀹氣€濄€傝嫢鍙屾柟鍧囧彲璇勫垎鑰岀粨鏋滀笉鍚屼簬鍘熸姤鍛婏紝濉啓鈥滄湭澶嶇幇鈥濆強涓ゆ満棣栨鍙拷璁ょ殑宸紓锛屼笉绛涙帀澶辫触閲嶈瘯锟?

| 鏈満杩愯 | 瀛樻。鍝堝笇 / 妗堜緥 | 姝ｅ紡瀹岃禌 / 娓告垙鐢ㄦ椂 | 缁撶畻鍚嶆 / 閬ユ祴鍚嶆 | 娉ㄥ叆銆佸彲璇勫垎銆佹仮澶嶇粨鏋滃強甯ф暟 | 璇佹嵁鐩綍 |
|---|---|---|---|---|---|
| 姝ｅ父 路 v8 | `a1d532bb鈥c5db`锛堟湰鍦版浛浠ｏ級 | 锟?/ 282.1 s | 8 / 7 | 鏃犳壈锟?| `log\cross_pc\20261209_181656\normal_v8` |
| 姝ｅ父 路 Combined | `a1d532bb鈥c5db`锛堟湰鍦版浛浠ｏ級 | 锟?/ 114.8 s | 8 / 7 | 鏃犳壈锟?| `log\cross_pc\20261209_181656\normal_combined` |
| 鎵板姩 路 v8 | `a1d532bb鈥c5db` / `test_right_a_18_f5400` | 锟?/ 158.8 s | 8 / 7 | 宸茶Е鍙戙€佸彲璇勫垎銆佹仮澶嶆垚锟?360 锟?| `log\cross_pc\20261209_181656\perturb_v8` |
| 鎵板姩 路 Combined | `a1d532bb鈥c5db` / `test_right_a_18_f5400` | 锟?/ 116.0 s | 8 / 7 | 宸茶Е鍙戙€佸彲璇勫垎銆佹仮澶嶆垚锟?161 锟?| `log\cross_pc\20261209_181656\perturb_combined` |

**鏈満缁撹锛堝凡鎵ц锟?*锛氫袱妯″瀷鍦ㄦ湰鍦版浛浠ｈ捣鐐瑰潎姝ｅ紡瀹岃禌锛屽悕娆″潎涓虹 8锛孋ombined 姝ｅ父鐢ㄦ椂鏇寸煭锟?14.8 s vs 282.1 s锛夈€傛寚瀹氭壈锟?`test_right_a_18_f5400` 涓嬪弻鏂瑰潎鍙瘎鍒嗕笖閮芥仮澶嶆垚鍔燂紙v8 360 甯с€丆ombined 161 甯э級锛屽洜锟?*鏈锟?*鍘熸姤鍛娾€渧8 澶辫触銆丆ombined 鎴愬姛鈥濓紱鍘熷洜鏄浛浠ｈ捣鐐逛笌鍘熸満鎭㈠瀛樻。涓嶅悓锛屾敞鍏ヨ惤鐐逛笉鍚屻€傚悕娆′笌鐢婚潰涓€鑷淬€傛湰鏈烘浛浠ｈ捣鐐逛笅 Combined 浠嶄紭锟?v8锛堟仮澶嶆洿蹇€佸畬璧涙洿蹇級锛屼絾涓嶆瀯鎴愬鍘熺粨璁虹殑绮撅拷澶嶇幇锛岄渶鍘熸満鎭㈠瀛樻。鍚庢墠鑳介獙璇侊紱褰撳墠涓嶈冻浠ユ嵁姝ゅ惁鍐充繚锟?Combined 锟?V9 鎭㈠鍊欓€夛紝涔熸湭璇佸疄锟?

鏈満鐜涓庡懡浠わ細commit `0e96bf8e33749433b88550903620fd87976540dd`锛沇indows-10-10.0.26300锛涚粺涓€瑙ｇ爜锟?.3 s 杞悜闄愬埗銆佺锟?8765锛涙甯哥粍涓庢壈鍔ㄧ粍鍧囩敤鍚屼竴 `mgba_start.state`锛涙渚嬩笌鏍″噯鏉ヨ嚜鍥哄畾鎻愪氦銆傚懡浠や笌閫愬眬 manifest/summary/events/screenshots 瑙佹壒鐩綍 `log\cross_pc\20261209_181656`锟?

鍙︼細宸插皾璇曗€滀笉浣跨敤鏈満瀛樻。鈥濓紝褰撳墠鏃犳硶瀹屾垚鈥斺€斿浐瀹氭彁浜や粨搴撴湭鎻愪氦浠讳綍 `.state`/`.ss0` 鏂囦欢锛屽師鏈虹殑鐖惰捣锟?`mgba_race8_native.state`锛堟垨 `mgba_start.ss0`锛夈€乣test_right_a_18_f5400` 瀵瑰簲鍙楁帶璧风偣锟?`eval_states_race8_manifest.json` 鍧囬渶鍚戠粍鍛樼储鍙栥€傛晠鏈満缁撹涓衡€滄浛浠ｈ捣鐐广€佹湭澶嶇幇鈥濓紱寰呭彇寰楀師瀛樻。鍚庢寜鍚屼竴鍛戒护閲嶈窇鍥涘眬锛屽啀浣滄渶缁堝垽瀹氾拷?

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

## 2026-12-11锝滀笅锟?agent 鎵ц浠诲姟锛氱簿锟?60 甯ч娴嬩笌鐙珛姣旇禌楠屾敹

**鐘舵€侊細寰呮墽琛岋拷?* 鏈疆瑕佸洖绛斾竴涓棶棰橈細缁欏畾涓€寮犲綋鍓嶇伆搴﹀浘鍜屼竴涓寔缁寜閿紝棰勬祴鍑虹殑锟?60 甯х敾闈紝鑳藉惁姣旂洿鎺ュ鍒跺綋鍓嶇敾闈㈡洿鏃╃粰鍑轰笌鐪熷疄鏈潵鐢婚潰涓€鑷寸殑 V8 杞悜寤鸿锛熶娇鐢ㄦ湰鍦板凡鏈夌殑閲囬泦銆佽缁冧唬鐮佸拰鍐荤粨锟?V8銆傛棫瀹為獙锟?284 缁勬牱鏈槸杩戜技閰嶅锟?4 鏉℃祴璇曟牱鏈笂妯″瀷鍏ㄥ浘 MAE 锟?18.15锛屽鍒跺綋鍓嶅抚锟?18.14銆傝繖涓暟瀛楀彧浣滄棫瀹為獙璁板綍銆俒鏃ц缁冩棩蹇梋(../SupervisedLearning/log/predict_train_20261210_115839.json)

1. **寤虹珛鏈疆瀹為獙鐩綍锟?* 锟?`SupervisedLearning/` 涓嬩负鏈疆鏍锋湰銆佹潈閲嶅拰鏃ュ織閫夋嫨鏂拌矾寰勩€傝褰曚唬鐮佺増鏈€佹ā鎷熷櫒鐗堟湰銆佸瓨妗ｅ搱甯屻€乂8 鏉冮噸鍝堝笇鍜岄殢鏈虹瀛愩€備繚鐣欐棫锟?`frame_predictor.pt`锛涜缁冩椂鏄惧紡鎸囧畾鏂版暟鎹洰褰曚笌杈撳嚭鏂囦欢銆傚厛纭 mGBA 鑳戒粠涓€浠芥鍦ㄩ┚椹剁殑 Peach Circuit 瀛樻。澶嶄綅锟?

2. **鏍稿疄骞朵慨姝ｉ噰闆嗘椂搴忥拷?* 鏈湴 `predict_collect.py` 鍒嗗紑璇诲彇鎴浘鍜屽抚鍙凤紝褰撳墠 `held_updates` 鏉ヨ嚜涓ゆ甯у彿鐩稿噺锛屼笖鍚屼竴瀛樻。鐨勫悇鍔ㄤ綔琚啓鎴愪笉锟?`anchor_id`銆備紭鍏堝锟?`prediction` 鍒嗘敮宸叉湁鐨勭簿纭噰闆嗘ˉ鎺ヤ笌鏍￠獙銆傜敱妯℃嫙鍣ㄥ湪璧风偣鍜岀粓鐐瑰悇鑷殑甯ц竟鐣岀紦瀛樻埅鍥惧拰甯у彿锛岃褰曡繖 60 娆℃洿鏂板疄闄呯敓鏁堢殑鎸夐敭銆備负鍚屼竴瀛樻。鐨勫垎鏀叡锟?`parent_race_id` 锟?`anchor_id`锛屼互鍔ㄤ綔鍙婇噸澶嶇紪鍙峰尯鍒嗚褰曘€傚墧闄や腑閫旀崲閿€佽法澶嶄綅銆佹彁鍓嶅畬璧涖€佸抚宸紓甯告垨缂哄浘鐨勯厤瀵癸紝骞惰褰曞師鍥狅拷?

3. **鍏堜氦涓€涓彲閲嶆斁鐨勫皬鏍凤拷?* 浠庡悓涓€鍏ュ集瀛樻。鍒嗗埆锟?`A`銆乣A+Left`銆乣A+Right` 锟?60 甯э紝鍐嶄粠鐩稿悓瀛樻。閲嶅涓€锟?`A`锛岃繖娆′汉涓哄欢锟?Python 璇诲彇銆備繚瀛樿捣鐐瑰浘銆佷笁寮犵湡瀹炴湭鏉ュ浘銆侀噸澶嶅垎鏀殑缁堢偣鍥惧拰甯ф棩蹇椼€傞€氳繃鏉′欢锛氬悇鍒嗘敮璧风偣鍥句竴鑷达紝姣忔潯璁板綍鐨勭洰鏍囧抚鎭颁负 `t+60`锛屽疄闄呮寜閿鐩栧叏锟?60 娆℃洿鏂帮紝閲嶅鍒嗘敮鐨勭粓鐐瑰浘涓€鑷淬€傚け璐ユ椂鍏堝畾浣嶅浣嶃€佹寜閿垨鎴浘鐨勯涓樊寮傦紝鍐嶉噸璺戞湰姝ワ拷?

4. **鎸夋暣鍦烘瘮璧涘垝鍒嗭紝鍐嶆墿閲囷拷?* 寤鸿棣栬疆锟?6 鍦虹嫭绔嬫瘮璧涳紝棰勫厛鍒嗕负 2 鍦鸿缁冿拷? 鍦洪獙璇侊拷? 鍦烘祴璇曪紱姣忓満鍏堜互锟?40 涓笉鍚岃捣鐐逛负閲囬泦鐩爣锛岃鐩栫洿閬撱€佸乏寮€佸彸寮拰鍋忚埅銆傛瘡涓捣鐐圭敓鎴愪笁涓姩浣滃垎鏀紝閲嶅鏍￠獙鍒嗘敮鍙涓€娆帮拷锟借緭鍑烘瘮璧涖€佸瓨妗ｃ€佸垎鏀拰闆嗗悎娓呭崟锛屾牳鏌ラ噸澶嶈建杩逛笌瀛樻。锛涘悓涓€姣旇禌鐨勫悇鍦堛€佸悓涓€瀛樻。娲剧敓鐨勫叏閮ㄥ垎鏀潎杩涘叆鍚屼竴闆嗗悎銆傛棫锟?`approx=1` 鏍锋湰鍗曠嫭瀛樻斁锟?

5. **璁粌涓€涓鍏堬拷瀹氱殑妯″瀷锟?* 锟?`predict_train.py` 鍜岀幇鏈夋畫宸娴嬪櫒锛屾部鐢ㄥ儚锟?L1 锟?0.2 鍊嶆搴︽崯澶憋紝寤鸿鍥哄畾 seed 2026銆乥atch 16銆佸涔犵巼 0.0002锛屼笂锟?40 epochs銆傦拷璁よ缁冨櫒璇诲彇姝ラ 4 鐨勬暣鍦哄垝鍒嗭紱鑻ュ綋鍓嶆寜閲囬泦鎵规锟?`run_id` 鑷姩鎷嗗垎锛屽厛鎺ュ叆宸蹭繚瀛樼殑姣旇禌娓呭崟銆傜敤楠岃瘉闆嗛€夊畾 checkpoint 鍚庨攣瀹氭潈閲嶅拰閰嶇疆锛岃褰曞疄闄呭懡浠ゃ€佹渶浣宠疆娆″拰璁粌鏃ュ織锟?

6. **鍦ㄧ暀鍑烘瘮璧涢獙鏀讹拷?* 瀵瑰悓涓€鏉℃牱鏈紝鎶婂綋鍓嶅浘銆侀娴嬫湭鏉ュ浘鍜岀湡瀹炴湭鏉ュ浘閫佸叆鍚屼竴涓喕锟?V8锛屼互鏈€鍚庝竴涓緭鍑轰綔鍙傜収銆傞€愬満鍒楀嚭澶嶅埗褰撳墠甯т笌棰勬祴鍣ㄧ殑宸﹁浆涓€鑷寸巼銆佸彸杞竴鑷寸巼銆佸悇鑷纭暟/鎬绘暟銆佹紡杞暟锛屼互鍙婂浐瀹氳禌閬撳尯锟?MAE锟?锟?55锛夈€傛煇鏂瑰悜鏃犳牱鏈椂锟?N/A銆傚啀瀵规瘡涓捣鐐癸紝鐢ㄥ悓涓€鍖哄煙 MAE 灏嗘瘡寮犻娴嬪浘涓庝笁寮犵湡瀹炲垎鏀浘鍖归厤锛屾姤鍛婃纭暟銆佹€绘暟鍜屽钩灞€鏁帮紱闇€瑕佸垽鏂寜閿甫鏉ョ殑澧炵泭鏃讹紝澧炲姞鍚岀粨鏋勩€佸悓棰勭畻銆佸彧鐪嬪浘鐨勫鐓с€傛祴璇曠粨鏋滃彧浣滄渶缁堣瘎鍒嗐€俒瀹屾暣鎸囨爣涓庢贩娣嗙煩闃靛彛寰刔(PreMetrics.md)

7. **鍥炲～缁撴灉锛岀粨鏉熸湰杞拷?* 鍦ㄦ湰鑺備笅杩藉姞鎵ц鏃ユ湡銆佷唬鐮佺増鏈€佽繍琛屽懡浠ゃ€佹暟鎹垝鍒嗘竻鍗曘€乧heckpoint銆佷笁鍒嗘敮瀵圭収鍥俱€侀€愭牱鏈〃鍙婇€愬満姹囨€荤殑璺緞銆傚垎鍒鏄庨娴嬪浘姣斿鍒跺綋鍓嶅抚澶氬垽瀵规垨灏戝垽瀵逛簡澶氬皯娆″乏杞拰鍙宠浆锛屼互鍙婁笁绉嶆寜閿殑鏈潵鑳藉惁琚尯鍒嗐€傝嫢鍙畬鎴愰噰闆嗘垨缁撴灉鎸佸钩锛岀収瀹炲啓鏄庡凡楠岃瘉鍒板摢涓€姝ワ紱娴嬭瘯闆嗕笂鐨勭粨鏋滄棤璁烘璐熼兘瑕佷繚鐣欙拷?

## 2026-12-12锝滃紑婧愪粨搴撹皟鐮旓細瑙嗚璇嗗埆 + 璇煶鎾姤

**鐩殑锟?* 瀵规瘮鍥涗釜 EPFL Mario Kart 寮€婧愪粨搴擄紝鍥炵瓟鍝釜瀹屾垚浜嗗畬鏁磋瑙夎瘑鍒笌璇煶鎾姤锛屽苟璁板綍鍏跺疄鐜版柟寮忋€備粨搴撳厠闅嗗湪 `C:\Users\43057\AppData\Local\Temp\opencode\mariorepos\`锛堜复鏃剁洰褰曪紝涓嶉殢椤圭洰鎻愪氦锛夛拷?

### 缁撹

- **`mario-KaRRt`**锛氬洓涓腑鏈€瀹屾暣锛岀鍒扮瀹炵幇鈥滆瑙夎瘑锟?锟?瑙勫垯鍐崇瓥 锟?璇煶鎾姤鈥濓紝骞跺寘鍚棴鐜瘎浼帮拷?
- **`Squad1`**锛氫篃瀹炵幇浜嗏€滄埅锟?锟?鏂瑰悜鍒嗙被 锟?璇煶鎻愮ず鈥濓紝閾捐矾瀹屾暣浣嗘ā鍨嬪拰瑙勫垯鏇寸畝鍗曪拷?
- **`AutoMario`**锛歂ES銆奡uper Mario Bros銆嬬殑 A3C/A3G 寮哄寲瀛︿範锛屼笉锟?Mario Kart锛屼篃娌℃湁璇煶锟?
- **`BlindKart`**锛歂64銆奙ario Kart 64銆嬬殑 TensorKart 寮忔ā浠垮涔狅紝鐢婚潰 锟?锟?锟?鍙筹紝鏃犺闊筹拷?

### mario-KaRRt 鐨勫疄锟?

1. **妯℃嫙鍣ㄤ笌閲囬泦**锛歴table-retro 锟?SNES銆奡uper Mario Kart銆嬶紝妯℃嫙鍣拷瀹氭€у彲鍥炴斁銆傚綍鍒跺彧瀛樻瘡甯ф寜閿€丷AM 鍙橀噺鍜屾牎楠屽拰锛屼笉瀛樿棰戯紱涔嬪悗锟?15 Hz锛堟瘡 4 甯э級鐢拷瀹氭€фā鎷熷櫒閲嶆柊娓叉煋鐢婚潰銆傛彁锟?15 鏉わ拷锟斤拷?Time Trial 璧风偣锛屼汉绫诲拰 bot 鍧囧彲閲囬泦锟?
2. **鏍囩锟?RAM 鐢熸垚**锛氭瘡鏉わ拷锟介亾鍏堬拷?RAM 鑷姩椹鹃┒鐢熸垚鍙傝€冪嚎锛屾妸鍗′竵杞︽姇褰卞埌鍙傝€冪嚎锛岃锟?8/16/32 鏍煎悗鐨勮浆寮被鍒拷?锟? 绉掑唴鏄惁鏈夊集銆佹槸鍚﹂€嗚銆佽矾缂樿窛绂汇€佸洖绾挎柟鍚戙€佷笅涓€寮柟鍚戝拰瑙掑害绛夈€侶UD 璁℃椂鍖哄煙閬帀锛涘乏鍙抽暅鍍忓寮猴紱鎸夋暣鏉わ拷锟介亾鍒掑垎璁拷?楠岃瘉/娴嬭瘯锟?
3. **瑙嗚妯″瀷**锛歁0 甯搁噺鍩虹嚎锛汳1 鍗曞抚锟?CNN锛汳2 4 甯у爢锟?CNN锛汳3 CNN + GRU锟? 甯у巻鍙诧級锛汳4 鍐荤粨 ImageNet ResNet18/MobileNetV3 缂栫爜鍣ㄣ€傚浠诲姟澶村垎鍒娴嬭浆寮垎绫汇€佽搴︺€亀arning銆侀€嗚銆佽矾缂樸€佸洖绾挎柟鍚戙€佽涓哄厠闅嗙瓑锛涚被鍒姞鏉冦€佹憚鍍忓ご鍔ｅ寲澧炲己锛涗富鎸囨爣锟?`turn_class_16` macro-F1锛屽苟鍋氱暀涓€璧涢亾浜ゅ弶楠岃瘉锟?
4. **瑙勫垯鍐崇瓥**锛氭ā鍨嬫垨 RAM oracle 浜х敓 `Perception`锛宍GuidancePolicy` 鐢ㄦ樉寮忚鍒欏鐞嗕紭鍏堢骇銆佽繛锟?2 甯э拷璁ゃ€佸喎鍗淬€侀伩鍏嶅乏鍙冲啿绐併€佹瘡寮彧鎶ヤ竴娆★紱杈撳嚭鍥哄畾璇嶈〃 `WRONG_WAY`銆乣BACK_LEFT/RIGHT`銆乣NUDGE_LEFT/RIGHT`銆乣LEFT/RIGHT_NOW`銆乣LEFT/RIGHT_SOON`銆乣STRAIGHT`銆乣NICE`銆侼OW 绾︽彁锟?1.3 绉掞紙32 鏍艰閲庯級锟?
5. **璇煶鎾姤**锛歚smk/speech.py` 锟?token 杞煭璇紝锟?macOS `say` 锟?Piper 棰勭敓鎴愬苟缂撳瓨 WAV锛宍pygame` 鎾斁锛涙敮鎸佸乏鍙冲０鍍忔彁绀洪煶锛岃闊充笌鎻愮ず闊冲垎閫氶亾銆俙scripts/live.py` 瀹炴椂寰幆锟?4 甯ф帹鐞嗕竴娆″苟鎾姤锛屽彟鏈夎捣璺戙€佸湀鏁般€佸畬璧涙椂闂存挱鎶ワ紱`scripts/benchmark_speech.py` 娴嬪悎鎴愬欢杩燂拷?
6. **楠屾敹**锛氱敤鍙惉璇煶銆佷笉鐪嬬敾闈㈢殑妯℃嫙鐩蹭汉椹鹃┒鍛橀棴鐜祴璇曪紝缁熻鍦堟暟銆佸嚭鐣屾瘮渚嬨€侀€嗚姣斾緥銆佹瘡鍒嗛挓璇彞鏁板拰璇煶寤惰繜锛涘锟?oracle 鎰熺煡涓庤瑙夋ā鍨嬶紝閲忓寲璇嗗埆璇樊瀵归┚椹剁殑褰卞搷锟?

鍏抽敭鏂囦欢锛歚mario-KaRRt/README.md`銆乣docs/07_guidance.md`銆乣docs/08_live_copilot.md`銆乣docs/05_training.md`銆乣docs/03_labels.md`銆乣docs/04_dataset.md`銆乣smk/guidance.py`銆乣smk/speech.py`銆乣smk/oracle.py`銆乣smk/blind_driver.py`銆乣scripts/live.py`銆乣smk/models.py`銆乣smk/inference.py`锟?

### Squad1 鐨勫疄鐜帮紙鏇寸畝鍗曪級

- BizHawk 锟?SNES Mario Kart锛孡ua 鎶婂綋鍓嶆埅鍥惧啓锟?`latest.txt`锛汸ython 锟?ResNet18 璇烩€滃綋鍓嶅抚 + 8 甯у墠鐨勪竴甯р€濓紙6 閫氶亾锛夛紝杈撳嚭 5 绫绘柟锟?`HARD_LEFT / LEFT / STRAIGHT / RIGHT / HARD_RIGHT`锛屽鍔犺浆鍚戣杈呭姪浠诲姟锟?
- 瀵硅繛锟?3 甯ф鐜囧彇骞冲潎锛宍Cues` 瑙勫垯鍐冲畾浣曟椂鎶ャ€佸悓涓€寮彧鎶ヤ竴娆帮拷锟介殧涓€娈垫椂闂存彁閱掞紱`make_voices.py` 锟?Windows 绯荤粺璇煶棰勭敓鎴愭瘡涓鑹茬殑 WAV 骞跺仛宸﹀彸澹板儚锛宍assist.py` 锟?`winsound` 鎾斁锟?
- 鐩告瘮 `mario-KaRRt`锛岀己灏戦€嗚/璺紭/鍥炵嚎鏂瑰悜绛夊浠诲姟鎰熺煡銆佹樉寮忚鍒欏眰鍜岄棴鐜瘎浼帮紱浣嗏€滄埅锟?锟?鏂瑰悜 锟?璇煶鈥濋摼璺畬鏁达拷?
- 鍏抽敭鏂囦欢锛歚Squad1/python/assist.py`銆乣Squad1/python/make_voices.py`銆乣Squad1/python/direction_model.py`銆乣Squad1/lua/assist.lua`銆乣Squad1/scripts/assist.ps1`锟?

### 鍙﹀涓や釜浠撳簱

- `AutoMario`锛欰3C/A3G 寮哄寲瀛︿範锛岃緭锟?NES銆奡uper Mario Bros銆嬬敾闈㈢洿鎺ュ鎸夐敭锛涗笉锟?Mario Kart锛屾棤璇煶/TTS锟?
- `BlindKart`锛歍ensorKart 椋庢牸妯′豢瀛︿範锛孨64銆奙ario Kart 64銆嬬敾锟?锟?锟?锟?鍙筹紱閲嶇偣鏄暟鎹寮恒€佹墜鏈烘媿鎽勯瞾妫掓€у拰妯″瀷瀵规瘮锛涙棤璇煶/TTS锟?

**瀵规湰椤圭洰鍙€熼壌鐨勭偣锟?* 鑻ュ悗缁鍦ㄨ瑙夐锟?鎺у埗涓婂姞璇煶鎻愮ず锛屽彲澶嶇敤 `mario-KaRRt` 鐨勫垎灞傜粨鏋勶紙鎰熺煡杈撳嚭缁撴瀯锟?`Perception`锛岃鍒欏眰鍗曠嫭璐熻矗鈥滀綍鏃惰銆佽浠€涔堚€濓紝TTS 鍙礋璐ｆ妸 token 鍙樿闊筹級锛屼究浜庢妸鍐荤粨 V8 鐨勮浆鍚戣緭鍑烘槧灏勬垚鍥哄畾鎻愮ず璇嶏紱`Squad1` 鐨勨€滃綋鍓嶅抚 + 鍘嗗彶甯р€濊緭鍏ュ拰姒傜巼骞虫粦/鍐峰嵈閫昏緫鍙洿鎺ョ敤浜庡噺灏戞彁绀烘姈鍔拷?

## 2026-12-12锝滀笅锟?agent 浠诲姟锛氬崟甯ч娴嬬害涓€绉掑悗鐨勯┚椹舵寚锟?

**鐩爣涓庣姸鎬侊拷?* 杈撳叆涓€寮犲綋鍓嶇伆搴﹀浘锛岃緭鍑轰汉绫荤ず鏁欒€呭湪绾︿竴绉掑悗瀹為檯閫夋嫨鐨勪笁绫绘寚浠わ細A銆丄+宸︺€丄+鍙炽€傜敤閫旀槸鎻愬墠璇煶鎻愮ず锛屽師 V8 缁х画鎵挎媴褰撳墠鍔ㄤ綔鎺у埗銆傚叏绋嬩娇鐢ㄥ凡缁忓綍濂界殑鏁版嵁銆傛湰鑺傚凡瀹屾垚婧愭枃浠跺拰璁粌缁勫抚闂撮殧鍒濇煡锛涘缓闆嗐€佽缁冦€侀獙鏀跺凡瀹屾垚锛岀粨鏋滆鏈妭鏈熬 [2026-12-12 鎵ц缁撴灉](#2026-12-12鎵ц缁撴灉鍗曞抚棰勬祴绾︿竴绉掑悗鐨勯┚椹舵寚浠ゅ凡瀹屾垚)銆傛湰浠诲姟鍙互鐙珛锟?12 锟?11 鏃ョ殑鏈潵鐢婚潰棰勬祴瀹為獙寮€灞曪拷?

### 1. 閿佸畾鏁版嵁涓庡垝锟?

娌跨敤 V8 checkpoint 璁板綍鐨勬暣鍦哄垝鍒嗭細璁粌 `run_01锟?8`锛岄獙锟?`run_09锟?0`锛屾渶缁堣瘎锟?`run_11锟?2`銆備粠 `SupervisedLearning/demonstrations/` 璇诲彇鍘熷 NPZ銆傞杞彧鐢ㄨ繖 12 涓父瑙勯┚椹舵枃浠讹紱绾犲亸鐗囨涓庤繎浼煎浘鍍忛厤瀵瑰崟鐙瓨鏀俱€傝褰曟簮鏂囦欢锟?V8 鏉冮噸鍝堝笇銆佺埗姣旇禌銆佸抚鍙疯寖鍥村拰姣忕被鏁伴噺銆傛牳鏌ヤ笉鍚屾枃浠舵槸鍚︽簮鑷浉鍚岃建杩规垨澶嶇敤浜嗗悓涓€瀛樻。鐗囨銆傚彟锟?V8 鍙婂叾鍒濆鍖栨潈锟?V6 鐨勬暟鎹潵婧愶紱鏃犳硶纭鏈杩囨椂锛屽皢缁撹鏍囦负鈥滄棦鏈夎褰曠暀鍑鸿瘎浼扳€濓紝璇存槑鍙兘閲嶅彔锟?

### 2. 鍙湪璁粌缁勯€夋嫨鍏ㄥ眬 k

棰勮鍊欓€変负鏁存暟 54锟?6 甯э紙鎸夐」锟?59.7275 FPS 锟?0.90锟?.11 绉掞級銆備富瀹為獙浣跨敤鍙€愭潯鏍稿鐨勮褰曞锛氬湪鍚屼竴鏉わ拷锟界画杞ㄨ抗涓紝鑻?`frame_numbers[j] - frame_numbers[i] == k`锛屼笖 j 鐨勫姩浣滃尯闂撮潪绌恒€乣masks[j]` 灞炰簬涓夌被锛岀敓锟?`frames[i] 锟?masks[j]`銆傚厑璁歌繖娈佃嚜鐒堕┚椹朵腑閫旀崲閿€傝捣鐐瑰浘锟?recorder 鍦ㄧ櫥璁板姩浣滆捣濮嬪抚鍓嶉噰闆嗭紝鍥犳 k 锟?*涓ゆ潯鍔ㄤ綔璁板綍璧峰甯х殑闂撮殧**锛屽疄闄呮埅鍥捐嚦鐩爣鎸夐敭鐨勬椂闂村彲鑳芥湁鍋忓樊銆備繚鐣欐闄愬埗锛涗笉浠ュ浐瀹氭暟缁勮鏁般€佽繎閭昏ˉ榻愭垨澶嶅埗鏍囩鍑戞牱鏈拷?

鍒濇煡鐢ㄧ殑锟?`run_01锟?8`銆備笅琛ㄦ槸鏃堕棿鎴冲拰鐩爣鎸夐敭婊わ拷锟借鍒欑殑鍊欓€夋暟锛屽皻鏈€愭鍓旈櫎澶嶄綅銆佸畬璧涘拰閲嶅杞ㄨ抗锟?

| k锛堝抚锟?| 54 | 55 | 56 | 57 | 58 | 59 | 60 | 61 | 62 | 63 | 64 | 65 | 66 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 璁粌鍊欓€夊 | 5 | 2 | 3,532 | 2,620 | 130 | 115 | 4 | 4 | 1,871 | **4,245** | 66 | 207 | 2 |

**棣栵拷?k=63锛岀害 1.055 绉掞拷?* 鍏朵腑鐩磋 2,504銆佸乏锟?1,114銆佸彸锟?627銆傛墽琛屾锟?3 鍚庡湪璁粌缁勯噸绠椾笂琛紝浠庝笁绫诲潎鏈夎鐩栫殑 k 涓彇鏈夋晥瀵规暟鏈€澶氳€咃紱骞冲眬鏃跺彇锟?60 鏈€杩戣€咃紝鍐嶅钩灞€鍙栬緝锟?k銆傞攣瀹氫竴锟?k 鍚庡鎵€鏈夋瘮璧涚粺涓€搴旂敤锛屼笉鏍规嵁娴嬭瘯鍑嗭拷鐜囨敼 k銆傝嫢鐮旂┒鈥滄煇甯ф寔缁敓鏁堢殑鎸夐敭鈥濓紝鍙彟鐢ㄥ尯闂磋鐩栧畾涔夛紱渚嬪 k=59 锟?6,397 涓鐩栧€欓€夛紝鑰岀簿纭褰曞鍙湁 115 涓€備袱绉嶈鏁板洖绛斾笉鍚岄棶棰橈紝鍒嗗紑鎶ュ憡锟?

### 3. 寤洪泦涓庨獙锟?

閫愭枃浠舵鏌ュ浘鍍忋€佹寜閿€佸抚鍙锋暟缁勯暱搴︼紝璇嗗埆闈炲崟璋冨抚鍙枫€佸浣嶃€佹寮忕粨鏉熷拰璁板綍涓柇锛屾寜杩炵画姣旇禌娈甸厤瀵广€傚厛鐢ㄥ姩浣滀綅琛ㄦ牳瀹炴柟鍚戯紝褰撳墠鏂囦欢锟?1=A锟?3=A+宸︼拷?7=A+鍙炽€傜洰鏍囦笉鍦ㄤ笁绫荤殑鏍锋湰鎸夊師鍥犺鏁般€傝緭鍑烘瘡瀵圭殑姣旇禌銆佽锟?i/j銆佽捣姝㈠抚銆乲銆佸綋鍓嶅強鏈潵鍔ㄤ綔銆侀泦鍚堬紱鍚屼竴璧风偣鐨勯噸澶嶈褰曞彧璁′竴娆帮拷锟芥瘡绫绘娊 10 渚嬶紝浼樺厛鏍告煡浠庣洿琛屽紑濮嬭浆銆佹崲鍚戙€佸嚭寮洖姝ｆ椂鐨勮捣鐐瑰浘銆佺洰鏍囧浘鍙婇偦杩戞寜閿褰曘€傝嫢鍙湁璁板綍鏃跺簭鍙獙璇侊紝鍦ㄦ姤鍛婁腑娉ㄦ槑鎴浘鐨勫疄闄呮洕鍏夋椂鍒绘湭鐭ワ拷?

### 4. 璺戝熀绾匡紝鍐嶈缁冧竴涓€欙拷?

瀵瑰悓涓€鎵瑰綋鍓嶅浘鍍忥紝鐢ㄥ喕锟?V8 鐨勫綋鍓嶅姩浣滆緭鍑洪娴嬩汉绫绘湭鏉ュ姩浣滐紝寰楀埌涓昏瀵圭収锛涘彟鎶ユ€荤寽璁粌缁勫鏁扮被鐨勬垚缁┿€傚锟?V8 鏉冮噸锛屽湪鏂扮洰褰曡缁冨崟鐙殑鍓嶇灮鍒嗙被鍣ㄣ€傝緭鍏ヤ粛锟?`uint8[160,240]` 鍗曞抚锛屽鐢ㄥ師鏈夊綊涓€鍖栥€佷簲涓彲璁粌灞傚拰涓夌被鍔ㄤ綔鏄犲皠銆傚缓璁杞敤 Adam銆佸涔犵巼 0.0001銆乥atch 64銆佹寜璁粌鏍囩棰戞鍔犳潈鐨勪氦鍙夌喌銆乻eed 2026銆佷笂锟?10 epochs銆傛瘡杞褰曢獙璇侀泦 macro-F1 鍜屼笁绫诲彫鍥炵巼锛屼互楠岃瘉 macro-F1 锟?checkpoint锛屽悓鍒嗛€夎緝鏃╄疆娆帮拷锟借褰曡缁冨懡浠ゃ€佹潈閲嶆潵婧愩€乲 鍜屽疄闄呴厤缃€傚彧鍒嗘瀽鏈潵鎸囦护锛岄娴嬭緭鍑烘帴璇煶棰勫憡锛屼笉绔嬪嵆浣滀负鑷姩椹鹃┒鎸夐敭鎵ц锟?

### 5. 鍦ㄧ暀鍑烘瘮璧涘垽鏂畠鏄惁鐪熸鈥滄彁鍓嶏拷?

閿佸畾鏉冮噸鍚庝竴娆わ拷锟斤拷?`run_11锟?2`锛屼笁涓柟娉曚娇鐢ㄧ浉鍚岃緭鍏ャ€佹爣绛惧拰鍒嗘瘝銆傞€愬満鍙婃眹鎬绘姤鍛婃贩娣嗙煩闃点€乵acro-F1銆佹湭鏉ュ乏锟?鍙宠浆鍙洖鐜囷紙姝ｏ拷锟?鎬绘暟锛夛紝浠ュ強鏈潵涓虹洿琛屾椂璇姤杞集鐨勬瘮渚嬨€傚崟锟?*褰撳墠浜虹被锟?A銆佹湭鏉ュ疄闄呰浆锟?*鐨勬牱鏈紝缁熻涓ょ妯″瀷鍚勮嚜鍒ゅ宸︺€佸彸鐨勬暟閲忥紝浠ュ強鏂版ā鍨嬩慨姝ｅ拰鏂板鐨勯敊璇€傜敾闈㈢浉閭汇€佺獥鍙ｉ噸鍙狅紝鎶ュ憡姣旇禌鏁板強鐙珛鍏ュ集浜嬩欢鏁帮紱鍚屼竴涓集鐨勮繛缁懡涓彧绠椾竴娆′簨浠躲€傝嫢鏌愬満缂哄皯涓€绫伙紝鍐欐槑鍒嗘瘝涓洪浂銆傚洖鏀惧彔鍔犲綋鍓嶅浘銆侀娴嬬洰鏍囨椂闂淬€佸綋锟?V8 杈撳嚭銆佸墠鐬绘ā鍨嬭緭鍑哄拰鏈潵鐪熶汉鎸夐敭锟?

### 6. 浜や粯涓庡喅锟?

涓嬫父 agent 鎵ц棣栬疆璁粌鍙婂悗缁井璋冩椂锛屼互[鍓嶇灮瑙嗚妯″瀷璁粌涓庡悗璁粌鐩爣涔(FutureAction_Goal.md)涓哄畬鏁存祦绋嬨€傛柊澧炴櫘閫氱画璁鐓т笌鍥伴毦浜嬩欢鍚庤缁冿紝涓よ疆鍊欓€夐攣瀹氬悗鍏辩敤涓€娆℃渶缁堬拷锟借瘎锟?

鍥炲～娓呮礂锟?k 鎵弿琛ㄣ€佹渶锟?k 鍙婄鏁般€佸悇闆嗗悎/鍔ㄤ綔鏁伴噺銆佹暟鎹竻鍗曘€佷袱涓ā鍨嬬殑鏍囪瘑銆佸彲澶嶇幇鍛戒护銆侀€愭牱鏈瘎浼拌〃鍜岃嚦灏戜竴缁勫垽锟?鍒ら敊鐨勫叆寮墖娈点€傝嫢鍓嶇灮妯″瀷鍦ㄥ乏鍙宠浆鍏ュ集浜嬩欢涓婂潎姣斿綋锟?V8 澶氬垽瀵癸紝涓旀湭鏉ョ洿琛岀殑璇姤鐜囦笉鍗囷紝鍙繘鍏ヨ闊抽鍛婅仈璋冦€傝嫢鏂瑰悜鏀剁泭涓嶄竴鑷存垨璇姤澧炲姞锛屽垪鍑轰氦鎹簡澶氬皯姝ｏ拷鎻愮ず涓庤鎶ワ紝鍐嶅喅瀹氭槸鍚︽帴鍏ャ€傛牱鏈笉瓒虫椂鎶ュ憡璇佹嵁杈圭晫锛涙湰杞笉杩藉姞褰曞埗锛屼篃涓嶄互娴嬭瘯缁撴灉鍙嶅閫夋嫨 k锟?

## 2026-12-12锝滄墽琛岀粨鏋滐細鍗曞抚棰勬祴绾︿竴绉掑悗鐨勯┚椹舵寚浠わ紙宸插畬鎴愶級

**鐘舵€侊細** 宸叉寜 [FutureAction_Goal.md](FutureAction_Goal.md) 瀹屾垚寤洪泦銆佺涓€杞墠鐬绘ā鍨嬨€佹櫘閫氱画璁€佸洶闅句簨浠跺悗璁粌鍜屼竴娆″皝瀛樻祴璇曘€傛湭鏂板褰曞埗锛涙祴璇曢泦鍙湪鍏ㄩ儴 checkpoint 鍐荤粨鍚庢煡鐪嬩竴娆★紝娌℃湁鐢ㄦ祴璇曠粨鏋滐拷?k銆佽皟闃堝€兼垨閲嶈銆傛柊澧炰唬鐮佷綅锟?`SupervisedLearning/future_build.py`銆乣future_train.py`銆乣future_eval.py`銆乣future_infer.py`銆乣src/future_action.py`锟?

**鐜涓庣増鏈拷?* 椤圭洰锟?`E:\exchange-epfl\Machine_Learning\Project2`锛涜缁冪幆锟?`D:\Anaconda\python.exe`锛孭yTorch 2.2.1锛孋UDA 鍙敤锛沄8 鏉冮噸 SHA256 `ed4c8257锟?14726d`銆傛暟鎹竻锟?SHA256 `d7e07ee1锟?5365f`锛岄厤瀵规枃锟?SHA256 `6646daae锟?54c6b`锟?

### 1. 鏁版嵁銆佸垝鍒嗕笌鏈€锟?k

娌跨敤 V8 checkpoint 鐨勬暣鍦哄垝鍒嗭細璁粌 `run_01锟?8`銆侀獙锟?`run_09锟?0`銆佹祴锟?`run_11锟?2`銆傚彧锟?12 涓父瑙勯┚锟?NPZ锛沗recovery_*`銆乣pairs_approx*` 锟?`old_corrections` 鏈繘鍏ョ洃鐫ｆ暟鎹€侼PZ 娌℃湁鐖舵瘮璧涘瓧娈碉紝`run_id` 鍗冲綍鍒舵爣璇嗭紱鏈彂鐜伴噸澶嶈建杩圭粍銆俈8 鐨勫垵濮嬪寲鏉ユ簮 V6 鏈兘鐙珛鏍稿疄锛屽洜姝ゆ湰杞粨璁烘寜鈥滄棦鏈夎褰曠暀鍑鸿瘎浼扳€濇姤鍛婏紝涓嶅绉版柊鐜╁鎴栨柊璧涢亾娉涘寲锟?

娓呮礂鍚庡彧鍦ㄨ缁冪粍锟?k锛氭寜鍚屼竴杩炵画娈靛唴 `frame_numbers[j] = frame_numbers[i] + k` 涓旂洰鏍囧姩浣滃睘锟?`{A, Right+A, Left+A}` 閰嶅銆傜粨鏋滃涓嬶細

| k | 54 | 55 | 56 | 57 | 58 | 59 | 60 | 61 | 62 | 63 | 64 | 65 | 66 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 鏈夋晥锟?| 5 | 2 | 3,532 | 2,620 | 130 | 115 | 4 | 4 | 1,871 | **4,245** | 66 | 207 | 2 |
| A | 0 | 0 | 2,052 | 1,550 | 72 | 66 | 0 | 0 | 1,071 | **2,504** | 37 | 121 | 0 |
| Right+A | 0 | 0 | 525 | 393 | 21 | 14 | 0 | 0 | 288 | **627** | 12 | 26 | 0 |
| Left+A | 5 | 2 | 955 | 677 | 37 | 35 | 4 | 4 | 512 | **1,114** | 17 | 60 | 2 |
| 褰撳墠 A鈫掑乏 | 4 | 1 | 559 | 386 | 20 | 20 | 3 | 3 | 309 | **673** | 10 | 34 | 1 |
| 褰撳墠 A鈫掑彸 | 0 | 0 | 298 | 212 | 10 | 6 | 0 | 0 | 171 | **340** | 4 | 12 | 0 |
| 瑕嗙洊璁粌锟?| 1 | 1 | 8 | 8 | 7 | 7 | 1 | 1 | 8 | **8** | 7 | 7 | 1 |

**閿佸畾 k=63锟?.055 s锛夛拷?* 涓夌被閮芥湁鏍锋湰鐨勫€欓€変腑瀹冩湁鏁堝鏈€澶氾紱锟?12 锟?12 鏃ュ垵鏌ユ帓鍚嶄竴鑷达紝娓呮礂鏈敼鍙橀€夋嫨銆傞泦鍚堟暟閲忥細

| 闆嗗悎 | 锟?| A | Right+A | Left+A | 褰撳墠 A鈫掑乏 | 褰撳墠 A鈫掑彸 |
|---|---:|---:|---:|---:|---:|---:|
| 璁粌 | 4,245 | 2,504 | 627 | 1,114 | 673 | 340 |
| 楠岃瘉 | 1,096 | 659 | 148 | 289 | 188 | 74 |
| 娴嬭瘯 | 1,056 | 616 | 154 | 286 | 181 | 69 |

**寤洪泦鏍￠獙锟?* 閲嶅 `(run,i,j)` 0锛屽抚宸笉锟?k 0锛岃法锟?0锛岄潪娉曠洰锟?0锛涗笉瑙勫垯甯ч棿闅斻€佽法娈垫嫆缁濄€丄鈫掑乏鏍囩涓変釜鍗曟祴閫氳繃銆傛瘡绫绘娊 10 瀵瑰叡 30 琛岃 `future_action/data/spot_check.csv`銆傛墍鏈夎缁冨婊わ拷锟?`frame_j - frame_i = 63`锛岃緭鍏ュ彧锟?`frames[i]`锛屾爣绛惧彧锟?`masks[j]`銆傛埅鍥炬洕鍏夊埌鎸夐敭鐨勭湡瀹炲欢杩熶粛鏈煡锛宬 鏄袱鏉″姩浣滆褰曡捣濮嬪抚鐨勯棿闅旓拷?

### 2. 璁粌閰嶇疆涓庢潈锟?

绗竴杞粠 V8 鍏嬮殕锛屼簲涓彲璁粌灞傚叏閮ㄥ井璋冿紱璁粌鍓嶅悓鍥炬瘮瀵瑰厠闅嗕笌锟?V8锛屾渶锟?logit 锟?0.0銆傚姞鏉冧氦鍙夌喌鐨勪笁绫绘潈閲嶄负 `[A 0.4143, Right+A 1.6545, Left+A 0.9312]`锛岀敱骞插噣璁粌缁勭洰鏍囬鏁拌绠椼€侫dam锛宭r 1e-4锛宐atch 64锛寃eight decay 1e-4锛宒ropout 0.05锛宻eed 2026锟?0 epochs锛屽叡 670 娆℃洿鏂帮紱鎸夐獙锟?macro-F1 閫夋ā锛屾渶浣崇 7 杞紝楠岃瘉 macro-F1 0.5157锟?

鍚庤缁冨潎浠庣涓€杞渶浣虫潈閲嶅嚭鍙戯紝lr 2e-5锛宐atch 64锟? epochs锛屽叡 335 娆℃洿鏂帮紝娌跨敤棣栬疆绫诲埆鏉冮噸鍜岄獙璇侀€夋ā銆傛櫘閫氱画璁渶浣崇 4 杞紝楠岃瘉 macro-F1 0.4839銆傚洶闅句簨浠跺悗璁粌浣跨敤 1,612 涓洶锟?鍏抽敭瀵癸拷?14 涓簨浠讹紙婕忔姤鍏ュ集 239 涓€佹姤锟?45 涓€佹纭叧閿集 165 涓紱鏍锋湰绫诲瀷锟?825 涓洿閬撹鎶ュ锛夛紱姣忔壒 75% 甯歌 + 25% 鍥伴毦锛屾瘡浜嬩欢姣忚疆鏈€澶氶噸锟?3 娆★紱鏈€浣崇 1 杞紝楠岃瘉 macro-F1 0.4308銆傚洶闅炬睜涓庨€愯疆鏃ュ織锟?`future_action/log/hard_pool_20261212_103402.csv` 鍜屽悓鐩綍璁粌鏃ュ織涓拷?

| 鏉冮噸 | 鏂囦欢 | 鏈€浣宠疆 | 楠岃瘉 macro-F1 | SHA256 |
|---|---|---:|---:|---|
| 绗竴杞墠锟?| `future_action/checkpoints/future_action_k63.pt` | 7 | 0.5157 | `eea187ca锟?1f1f0c8` |
| 鏅€氱画锟?| `future_action/checkpoints/future_action_k63_normal.pt` | 4 | 0.4839 | `55331cb0鈥1d69e` |
| 鍥伴毦浜嬩欢鍚庤锟?| `future_action/checkpoints/future_action_k63_hard.pt` | 1 | 0.4308 | `19a62cf8鈥2c96286` |

### 3. 灏佸瓨娴嬭瘯锛坮un_11锟?2锛屼竴娆わ拷锟戒及锛?

鎵€鏈夋柟娉曞叡锟?1,056 涓祴璇曞銆佸悓涓€ k銆佸悓涓€杈撳叆鍜岀湡瀹炴湭鏉ュ姩浣溿€備簨浠跺彛寰勶細浠庤繛缁ず鏁欎腑锟?A鈫掑乏/鍙冲垏鎹㈠畾涔変簨浠讹紱姣忎釜浜嬩欢鍙彇鐩爣琛岃窛鍒囨崲寮€濮嬫渶杩戙€佷笖褰撳墠浠嶄负 A 鐨勪竴瀵逛綔涓洪敋鐐癸紝姣忎簨浠惰瘎鍒嗕竴娆★紱鏈鐩栦簨浠跺彟鎶ワ拷?

| 妯″瀷 | 娴嬭瘯锟?| macro-F1 | 宸﹀彫锟?| 鍙冲彫锟?| 鐩磋璇姤锟?| 宸﹀集浜嬩欢鍛戒腑/鍙瘎锟?| 鍙冲集浜嬩欢鍛戒腑/鍙瘎锟?|
|---|---:|---:|---:|---:|---:|---:|---:|
| 澶氭暟绫伙紙A锟?| 1,056 | 0.2456 | 0.0 | 0.0 | 0.0 | 0/63 | 0/40 |
| 鍐荤粨 V8 | 1,056 | 0.3418 | 0.3566 | 0.2143 | 0.5276 | 12/63 | 7/40 |
| 绗竴杞墠锟?| 1,056 | **0.4948** | 0.4371 | 0.4805 | **0.3912** | **18/63** | **19/40** |
| 鏅€氱画锟?| 1,056 | 0.4849 | 0.5699 | 0.5844 | 0.5471 | 22/63 | 21/40 |
| 鍥伴毦浜嬩欢鍚庤锟?| 1,056 | 0.4279 | 0.6399 | 0.7143 | 0.7419 | 30/63 | 26/40 |

**涓変釜鏈€鏈夋剰涔夌殑鏁板瓧锟?* 绗竴杞祴锟?macro-F1 0.4948锛岄珮浜庡喕锟?V8 锟?0.3418 鍜屽鏁扮被锟?0.2456锛涘乏鍙冲叆寮簨浠跺懡锟?18/63 锟?19/40锛岄珮锟?V8 锟?12/63 锟?7/40锛涚洿閬撹鎶ョ巼 39.1%锛屼綆锟?V8 锟?52.8%銆備絾绗竴杞粛婕忔帀澶ч儴鍒嗗叆寮紝鐩撮亾锟?5 娆＄害锟?2 娆わ拷锟芥姤锛屼笉鑳藉綋浣滃彲闈犻鍛婏拷?

**鏈鐩栦簨浠讹拷?* 宸﹀集浜嬩欢鎬绘暟 87锛屽彲璇勫垎 63锛屾湭瑕嗙洊 24锛涘彸寮簨浠舵€绘暟 70锛屽彲璇勫垎 40锛屾湭瑕嗙洊 30銆傛湭瑕嗙洊涓嶇瓑浜庨娴嬮敊锛岃€屾槸娌℃湁鈥滃綋鍓嶄粛锟?A銆佺洰鏍囪鍦ㄥ集鍐呪€濈殑鍚堟牸閿氱偣锟?

**瀹為檯鎻愬墠閲忥紙浠呭懡涓簨浠讹級锟?* 绗竴杞乏寮腑浣嶆暟 1.055 s锟?.519锟?.055 s锛夛紝鍙冲集涓綅锟?0.938 s锟?.636锟?.055 s锛夛紱杩欐槸浠庤緭鍏ヨ褰曞抚鍒扮湡瀹炶浆鍚戣捣濮嬪抚鐨勮窛绂伙紝涓嶆槸缁熶竴瀹ｇО鎻愬墠锟?k 甯э拷?

**閫愬満涓€鑷存€э拷?* `run_11`锛氱涓€锟?macro-F1 0.4889銆佸乏/鍙充簨锟?10/30 锟?9/19銆佺洿閬撹锟?0.400锛沄8 锟?0.3115锟?/30 锟?2/19锟?.529銆俙run_12`锛氱涓€锟?0.5008锟?/33 锟?10/21锟?.383锛沄8 锟?0.3707锟?/33 锟?5/21锟?.526銆傜涓€杞湪涓ゅ満閮戒紭锟?V8銆傛櫘閫氱画璁拰鍥伴毦鍚庤缁冨湪涓ゅ満閮芥彁楂樹簡浜嬩欢鍛戒腑锛屼絾涔熼兘鍦ㄤ袱鍦烘彁楂樹簡鐩撮亾璇姤锟?

**閫愪緥鍙樺寲锟?* 绗竴杞浉锟?V8锟?13 涓敊璇彉姝ｏ拷锟?65 涓纭彉閿欒锟?2 涓乏鍙虫姤鍙嶏紱鎸夌湡瀹炵被锛孉 锟?+195/锟?11锛屽彸锟?+48/锟?锛屽乏锟?+70/锟?7銆傛櫘閫氱画璁浉瀵圭涓€杞細+54/锟?6锟? 涓乏鍙虫姤鍙嶏紝96 涓€滃鍙橀敊鈥濆叏閮ㄦ槸鏈潵鐩磋銆傚洶闅惧悗璁粌鐩稿绗竴杞細+94/锟?16锟? 涓乏鍙虫姤鍙嶏紝216 涓€滃鍙橀敊鈥濆叏閮ㄦ槸鏈潵鐩磋锛涗簨浠跺懡涓噣锟?19 涓紝浣嗗锟?216 涓洿閬撹鎶ユ牱鏈€傚洶闅惧悗璁粌鐩稿鏅€氱画璁細+42/锟?22锟? 涓乏鍙虫姤鍙嶃€傚師濮嬮€愭牱鏈〃锟?`future_action/eval/per_sample.csv`锟?

**鎴愬姛/澶辫触鍥炴斁锟?* 鎴愬姛渚嬶細`run_12` 杈撳叆锟?368銆佺洰鏍囪 378锛岀湡瀹炴湭锟?`Right+A`锛沄8 鍜岀涓€杞姤 `A`锛屽洶闅惧悗璁粌锟?`Right+A`銆傚け璐ヤ緥锛歚run_12` 杈撳叆锟?365銆佺洰鏍囪 375锛岀湡瀹炴湭锟?`A`锛涚涓€杞姤 `A`锛孷8銆佹櫘閫氱画璁拰鍥伴毦鍚庤缁冮兘锟?`Left+A`銆傚浘锟?`future_action/eval/panels/success_run_12_i368_j378_trueRight+A.bmp` 锟?`future_action/eval/panels/failure_run_12_i365_j375_trueA.bmp`锟?

### 4. 缁撹銆佸喅绛栦笌璇佹嵁杈圭晫

**褰撳墠鐢婚潰鏄惁鍖呭惈瓒充互鎻愬墠鍒ゆ柇杞悜鐨勪俊鎭紵** 閮ㄥ垎鍖呭惈锛氱涓€杞樉钁椾紭浜庡喕锟?V8 鍜屽鏁扮被锛岃鏄庣敾闈㈡湁鍙敤淇″彿锛涗絾宸﹀彸鍏ュ集鍙懡涓害 29% 锟?48% 鐨勫彲璇勫垎浜嬩欢锛岀洿閬撹锟?39%锛岃繕涓嶈冻浠ュ崟鐙敮鎾戝彲闈犵殑璇煶棰勫憡锟?

**閽堝鎬у悗璁粌鍏蜂綋澶氭晳鍥炰簡鍝嚑涓集銆佷粯鍑轰簡澶氬皯娆＄洿閬撹鎶ワ紵** 鍥伴毦鍚庤缁冩妸宸﹀集鍛戒腑锟?18 鎻愬埌 30锟?12锛夈€佸彸寮粠 19 鎻愬埌 26锟?7锛夛紝浠ｄ环鏄洿閬撹鎶ョ巼锟?39.1% 鍗囧埌 74.2%锟?35.1 涓櫨鍒嗙偣锛夛紝216 涓湭鏉ョ洿琛屾牱鏈鏀规姤鎴愯浆寮紱macro-F1 鍙嶈€屼粠 0.4948 闄嶅埌 0.4279銆傛櫘閫氱画璁皯涓€浜涳細锟?22銆佸彸 21锛岀洿閬撹锟?54.7%锛宮acro-F1 0.4849锟?

**鐜版湁璇佹嵁鏀寔淇濈暀鍝釜鏉冮噸鍋氫笅涓€娆℃紨绀猴紵** 淇濈暀 `future_action_k63.pt`銆傚畠鏄敮涓€鍦ㄥ乏鍙冲叆寮懡涓笂閮介珮锟?V8 涓旂洿閬撹鎶ヤ笉鍗囩殑鍊欓€夛紱涓ゆ潯鍚庤缁冮兘娌℃湁閫氳繃鈥滃乏鍙冲懡涓笉闄嶄笖鐩撮亾璇姤涓嶅崌鈥濈殑鏅嬬骇闂ㄦ銆傚畠鍙互鎺ュ叆璇煶棰勫憡鐨勭锟?鑱旇皟鎺ュ彛锛屼絾蹇呴』闄愬畾涓衡€滈鍛娾€濊€岄潪鍗虫椂鎺у埗锛屽苟鍦ㄧ湡瀹炶闊崇敤鎴峰疄楠屼腑缁х画楠岃瘉锟?

**鏈墽锟?寰呮祴锟?* 鏈仛鐪熷疄璇煶鍚堟垚銆侀棴鐪肩帺瀹堕棴鐜垨鐢ㄦ埛鐮旂┒锛涙湭鏂板褰曞埗锛涙湭娴嬫憚鍍忓ご鍒版寜閿殑鐪熷疄寤惰繜锛涙湭楠岃瘉 V6 鏄惁鏇捐杩囪繖浜涜褰曘€備笂杩板潎淇濈暀涓哄悗缁伐浣溿€傛祴璇曢泦鍙湪鍐荤粨鍚庢煡鐪嬩竴娆★紝缁撴灉鏃犺姝ｈ礋鍧囦繚鐣欙拷?

### 5. 澶嶇幇鍛戒护锛堜粠椤圭洰鏍圭洰褰曪級

```powershell
D:\Anaconda\python.exe SupervisedLearning/future_build.py
D:\Anaconda\python.exe SupervisedLearning/future_train.py --mode first
D:\Anaconda\python.exe SupervisedLearning/future_train.py --mode normal --init SupervisedLearning/future_action/checkpoints/future_action_k63.pt
D:\Anaconda\python.exe SupervisedLearning/future_train.py --mode hard --init SupervisedLearning/future_action/checkpoints/future_action_k63.pt
D:\Anaconda\python.exe SupervisedLearning/future_eval.py
D:\Anaconda\python.exe SupervisedLearning/future_infer.py --pairs SupervisedLearning/future_action/data/pairs_k63.npz --index 0 --json
```

`future_infer.py` 杈撳嚭鍔ㄤ綔銆佷笁绫绘鐜囥€佽緭锟?鐩爣甯у拰鎸夊疄锟?k 鐢熸垚锟?`~1.05 s ahead` 璇箟璇存槑锛沗driver.py` 浼氭嫆缁濆姞锟?`task=future_action` 鐨勬潈閲嶏紝閬垮厤鎶婇鍛婃ā鍨嬭鐢ㄤ簬鍗虫椂鎺у埗锟?

### 6. 浜х墿绱㈠紩

- 鏁版嵁锛歚SupervisedLearning/future_action/data/{manifest.json,k_scan.json,pairs_k63.npz,pairs_k63.csv,events.csv,spot_check.csv,build_checks.json}`
- 鏉冮噸锛歚SupervisedLearning/future_action/checkpoints/{future_action_k63.pt,future_action_k63_normal.pt,future_action_k63_hard.pt}`
- 璁粌鏃ュ織锛歚SupervisedLearning/future_action/log/future_train_first_20261212_103322.json`銆乣future_train_normal_20261212_103350.json`銆乣future_train_hard_20261212_103402.json`銆乣hard_pool_20261212_103402.csv`
- 璇勪及锛歚SupervisedLearning/future_action/eval/{summary.json,per_run.csv,per_sample.csv,events.csv,panels.json,panels/*.bmp}`

## 2026-12-12锝滆闊冲垎鏀氦鎺ワ細鍏堟祴鐜版湁鎾姤锛屽啀鎺ュ墠鐬绘彁锟?

**锟?Coding agent 鐨勪换鍔★細** 鐢ㄥ悓涓€锟?60 绉掑喅绛栨祦姣旇緝榛樿鎾姤涓庤仛鍚堟挱鎶ワ紝锟?Boheng 涓€浠藉湪鑷繁鐢佃剳涓婂彲鐓у仛鐨勬祴璇曡鏄庛€傜涓€杞洖绛斾笁涓棶棰橈細宸﹀彸鏂瑰悜鏄惁鎾銆佸揩閫熷彉鍖栨椂鑳藉惁鍚畬鏁翠釜鏂瑰悜璇嶃€佺湡姝ｉ渶瑕佽浆寮墠杩樿兘鎻愬墠澶氫箙鍚埌銆備娇鐢ㄧ幇鎴愭潈閲嶅拰宸叉湁褰曞儚/鏃ュ織鍗冲彲锟?

### 1. 宸叉牳瀹炵殑鐗堟湰涓庡緟娴嬭竟锟?

- 宸蹭粠杩滅鏍稿疄 `audio-output`锛屾湰娆℃鏌ュ浐瀹氬湪 `545e4d849dc3446b4034df2b5fc79a9696734209`銆備粨搴撴牴鐩綍鏈夋ā鍧椼€佸疄鏃舵紨绀哄拰鎺ュ叆璇存槑銆俒鎺ュ叆璇存槑](https://github.com/epfl-thl2/MLproject2026-FSD-Full-Self-Drifting/blob/545e4d849dc3446b4034df2b5fc79a9696734209/AudioOutput_Integration.md) 路 [璇煶妯″潡](https://github.com/epfl-thl2/MLproject2026-FSD-Full-Self-Drifting/blob/545e4d849dc3446b4034df2b5fc79a9696734209/audio_output.py) 路 [娓告垙婕旂ず](https://github.com/epfl-thl2/MLproject2026-FSD-Full-Self-Drifting/blob/545e4d849dc3446b4034df2b5fc79a9696734209/in_game_audio_demo.py)
- **骞冲彴鐘舵€侊拷?* 缁勫憳鎶ュ憡锟?macOS 瀹為檯鎺ュ叆娓告垙銆傝鎻愪氦杩樺疄鐜颁簡 Windows PowerShell/System.Speech 鍚庣锛屾枃妗ｆ爣涓哄緟 Windows 瀹炴満楠岃瘉銆傛湰鍦版鍓嶇敤鐙珛鑴氭湰鐢熸垚杩囪嫳锟?WAV锛屽彧璇佹槑鍗曞抚鍒伴煶棰戞枃浠惰繖鏉わ拷锟藉緞鍙敤锟?
- **鎸囦护涓庢挱鏀撅拷?* 榛樿 baseline 瀵硅繛缁浉锟?mask 鍘婚噸锛屾柟鍚戝彉鍖栨椂鏂拌姹傚彲鏇挎崲姝ｅ湪鎾殑鐭锟?锟?7锟?3 鍒嗗埆瀵瑰簲 Accelerate銆乀urn right銆乀urn left銆傝嫢浼犲叆绫诲埆绱㈠紩锛岄渶瑕佸悓鏃朵紶 checkpoint 锟?`class_masks`銆傜粍鍛樿瀵熷埌锟?9 娆″喅锟?绉掞紱娓告垙鍏ュ彛榛樿璇锋眰 15 Hz锛屾祴璇曞簲鎸夋椂闂存埑鎶ュ憡瀹為檯棰戠巼锟?
- **宸叉湁鑱氬悎鍘熷瀷锟?* 妯″潡鍐呭凡瀹炵幇 `StatefulSpeechMapper`銆佺ǔ瀹氭椂锟?`debounce` 锟?full/short 涓ゅ璇嶈〃锛屾棩蹇楀洖鏀惧彲寮€鍚紱褰撳墠娓告垙婕旂ず鍚姩鏃朵粛浣跨敤 baseline锛孋LI 娌℃湁鏆撮湶 `--policy`銆傚厛姣旇緝宸叉湁鍘熷瀷锛岋拷璁ゆ湁鏀剁泭鍚庡啀鎶婄瓥鐣ラ€夋嫨鎺ュ埌瀹炴椂鍏ュ彛锟?
- **妯″瀷鍒嗗伐锟?* 鍒嗘敮榛樿璇诲彇鍗虫椂椹鹃┒锟?`bc_model_v8.pt`锛涙湰鍦伴杞墠鐬绘潈锟?`future_action_k63.pt` 杈撳嚭锟?1.055 绉掑悗鐨勫姩浣溿€傚垎鍒爣锟?`current` 锟?`ahead`锛屽疄鏃堕鍛婄敤 鈥淟eft turn ahead锟?绛夋槑纭瘝璇€傚師锟?stateful 璇嶈〃閲屾湁 鈥淪traighten up鈥濃€淜eep turning left鈥濓紝鐩存帴鐢ㄤ簬鏈潵鍔ㄤ綔鍙兘璁╃帺瀹惰浠ヤ负瑕佺珛鍗虫搷浣溿€傛柊璁粌缁撴灉涓嶉樆濉炴湰杞仈璋冿拷?

### 2. 娴嬭瘯椤哄簭鍙婇€氳繃鏉′欢

1. **鐙珛妫€鍑猴拷?* 鍦ㄥ崟鐙洰褰曞厠锟?`audio-output` 骞舵牳瀵规彁浜わ紱涓嬪垪鍛戒护浠庡惈 `audio_output.py` 鐨勪粨搴撴牴鐩綍鎵ц銆傞€夌敤瀹夎浜嗚椤圭洰渚濊禆锟?Python銆傝锟?OS銆丳ython銆佽闊冲悕绉般€佽閫熴€佽緭鍑鸿澶囥€佹ā鍨嬪搱甯屻€侻ac 璁板綍 `say`锛學indows 璁板綍 PowerShell 涓庡彲鐢ㄧ殑鑻辫璇煶锟?
2. **鍏堟祴鏄犲皠锛屽啀寮€澹伴煶锟?* 杩愯涓嬫柟鑷祴锛涙寜椤哄簭璇曞惉 1/17/33锛岃涓嬪惉鍒扮殑鍘熻瘽骞舵鏌ュ乏鍙虫病鏈変簰鎹?锟?锟斤拷瀵逛竴娈垫寔缁乏杞紝baseline 搴斿彧鎻愪氦棣栨鍙樺寲銆傚啀璇曗€滃乏鈫掑彸鈫掑乏鈥濈殑鐭棿闅斿簭鍒楋紝鍖哄垎璇锋眰琚浛鎹笌瀹為檯鍚埌鍗婂彞銆傞€氳繃鏉′欢鏄姩浣滄槧灏勫叏閮ㄦ纭€佹祴璇曞畬鎴愬悗鏃犳畫锟?TTS 杩涚▼锛涙病鏈夐煶棰戣澶囩殑杩愯鍙爣涓洪€昏緫娴嬭瘯锟?
3. **澶嶇幇鍘熼棶棰橈拷?* 鍏堢敤榛樿 V8銆乥aseline 鍙婂彧锟?mGBA 婕旂ず杩愯鑷冲皯 60 绉掞紝鍦ㄥ悓涓€娈垫棩蹇楅噷淇濈暀鎸佺画鍚屽悜銆佺煭鏆傚弽鍚戜笌鐪熷疄鎹㈠悜銆傦拷淇濈帺瀹朵繚鏈夋寜閿帶鍒舵潈銆傚疄娴嬪喅锟?Hz銆佸姩浣滃彉鍖栨鏁般€佽姹備笌鍙栨秷娆℃暟锛涘悓姝ュ綍鍒剁郴缁熼煶棰戝苟鏍囪鏂瑰悜璇嶅惉鍏ㄣ€佸惉涓€鍗娿€佸畬鍏ㄦ病鍚埌涓夌缁撴灉銆傛父鎴忕敾闈㈠拰褰曢煶鐢ㄥ悓涓€鏃堕棿鍩哄噯瀵归綈锟?
4. **瀵瑰悓涓€杈撳叆锟?A/B锟?* 鍥哄畾鐩稿悓鐨勬椂闂淬€佸姩浣滃簭鍒椼€侀煶鑹插拰璇€燂紝鍒嗗埆鍥炴斁 baseline銆乻tateful锛堝厛鐢ㄩ粯锟?0.35 绉掞級鍙婄浉锟?stateful 閰嶇疆涓嬬殑鐭瘝琛紝锟?dry-run 鍐嶈瘯鍚€傝嫢婕忔帀鐭集锛屽湪寮€鍙戝綍鍍忛澶栨瘮锟?0.20 绉掑苟璁板綍浠ｄ环銆傞€夊畾鍚庣敤鍙︿竴娈靛綍鍍忥拷璁ゃ€傛瘮杈冩紡鎺夌殑鐪熷疄鎹㈠悜锛岄伩鍏嶆妸鈥滄彁绀哄叏闈欓煶鈥濊绠楁垚鏀硅繘锟?
5. **鎺ラ杞墠鐬绘ā鍨嬶拷?* 鍏堢敤鏈湴宸叉湁 `run_09/10` 杩炵画甯х敓鎴愬師鏃堕棿椤哄簭鐨勯鍛婃祦锛涙ā鍨嬪彧鍔犺浇涓€娆★紝锟?checkpoint 瑙ｇ爜骞跺甫涓婃簮甯с€佹椂闂淬€佺洰鏍囧抚涓庤繃鏈熸椂闂淬€傚垎寮€杩愯鍗虫椂涓庨鍛婁袱涓ā寮忋€傜洰鏍囪繃鏈熴€侀娴嬭鏂版柟鍚戝彇浠ｆ垨璺熻釜涓㈠け鏃讹紝鎾ら攢鏈挱棰勫憡銆傞獙璇佸悗鍐嶆妸绛栫暐銆佽瘝琛ㄤ笌妯″瀷鏉ユ簮浣滀负瀹炴椂鍏ュ彛鍙傛暟銆傛憚鍍忓ご涓庤嚜瀹氫箟闊宠壊鍙嫭绔嬮獙鏀讹拷?
6. **浜ゅ洖璇佹嵁鍜屼竴椤垫搷浣滃崱锟?* 缁欏嚭 Mac 锟?Windows 鐨勮繍琛岀洰褰曘€佺湡瀹炴墽琛屽懡浠ゃ€佸浣曢€夎闊炽€佸湪鍝噷鍔犺浇 Lua銆佸浣曞紑锟?缁撴潫褰曞埗銆佹甯告椂璇ョ湅锟?鍚埌浠€涔堛€傛瘡涓钩鍙板垎鍒～鈥滄湰鏈洪€氳繃 / 缁勫憳鎶ュ憡 / 鏈祴鈥濄€傞檮 60 绉掗厤瀵规棩蹇椼€佺郴缁熼煶棰戙€佹眹鎬昏〃锛屼互鍙婁竴涓埅鏂渚嬩笌涓€涓纭彁鍓嶆挱鎶ユ渚嬬殑鏃堕棿鎴筹拷?

### 3. Coding agent 鍙洿鎺ヤ娇鐢ㄧ殑鍏ュ彛

浠ヤ笅鏄浐瀹氭彁浜ゅ凡鏈夌殑鍛戒护銆傚厛鎵ц鑷祴锛屽啀鍦ㄤ氦浜掑紡妗岄潰璇曞惉銆傚疄锟?Python 鍚姩鍣ㄥ彲鎸夌幆澧冩浛鎹?锟?锟?

```text
python audio_output.py --self-test
python -c "from audio_output import available_voices; print(available_voices())"
python audio_output.py --self-test --speak --wait-for-speech --voice auto --rate 220
python audio_output.py --lifecycle-test --rate 220
python in_game_audio_demo.py --self-test
python in_game_audio_demo.py --duration 60 --voice auto --rate 220
```

**鍥炴斁鍓嶆鏌ユ棩蹇楁牸寮忥拷?* 娓告垙婕旂ず锟?`type=decision`锛沗--replay-log` 锟?`--evaluate-log` 鐨勫姞杞藉櫒璇诲彇 `type=control_step`銆傝嫢杈撳叆鏄紨绀烘棩蹇楋紝鐢熸垚娲剧敓鏂囦欢 `replay_control_steps.jsonl`锛屾寜鍘熼『搴忔嫹璐濆喅绛栬锟?`wall_time` 锟?`predicted_mask` 骞惰缃锟?type锛屼繚鐣欏師鏃ュ織涓庤鍙枫€傛鏌ュ師鍐崇瓥鏁般€佽浆鎹㈡暟銆佹湁锟?mask 鏁般€佹椂闂磋法搴︼紝閬垮厤鍥炴斁鍒扮┖鏂囦欢銆傚墠鐬荤绾挎祦浠ユ簮甯у樊/59.7275 鏋勯€犱互绉掕鐨勫洖鏀炬椂闂达紝骞舵槑纭爣涓烘ā鎷熷櫒鏃堕棿锟?

```text
python audio_output.py --evaluate-log replay_control_steps.jsonl
python audio_output.py --replay-log replay_control_steps.jsonl --policy baseline --limit-seconds 60 --dry-run
python audio_output.py --replay-log replay_control_steps.jsonl --policy stateful --debounce 0.35 --vocabulary full --limit-seconds 60 --dry-run
python audio_output.py --replay-log replay_control_steps.jsonl --policy stateful --debounce 0.35 --vocabulary short --limit-seconds 60 --dry-run
```

鍘绘帀 `--dry-run` 骞跺浐瀹氱浉鍚岀殑 `--voice auto --rate 220` 鍋氫笁涓湁澹板洖鏀俱€傚疄鏃跺叆鍙ｅ惎鍔ㄥ悗鎸夌粓绔彁绀哄湪 mGBA 鍔犺浇璇ユ鐢熸垚鐨勫彧锟?Lua銆傚皢瀹炴祴寰楀埌鐨勫叿浣撴搷浣滆ˉ杩涙搷浣滃崱锟?

### 4. 姣旇緝涓庡彇锟?

| 鎸囨爣 | 鍚屼竴鏃堕棿绐楃殑缁熻鏂规硶 |
|---|---|
| 鎾姤璐熸媴 | 鍐崇瓥锟?绉掋€佸疄闄呮柊鍚姩鐭/鍒嗛挓銆佸畬鏁存柟鍚戣瘝鏁帮紱璇锋眰鏁板崟鍒楋紝`announce() == True` 浠呬唬琛ㄥ凡鎻愪氦锟?|
| 涓柇浠ｄ环 | 琚腑鏂笖鏂瑰悜璇嶆湭鍚叏鐨勬潯锟?/ 宸插紑濮嬬殑鏂瑰悜鎻愮ず鏁帮紱鎻愬墠鍙栨秷鐨勮繃鏃舵柟鍚戝彟澶栫粺璁帮拷?|
| 鍏ュ集鎻愮ず鏁堟灉 | 瀵规湁鐪熶汉鍔ㄤ綔鏍囩鐨勫洖鏀撅紝鎸夌湡瀹炲乏鍙冲叆寮簨浠惰鈥滆浆鍚戝墠宸插惉娓呮纭柟鍚戔€濇暟 / 鍙瘎鍒嗕簨浠舵暟锛岄€愭柟鍚戞姤鍛娿€傚彟鎶ョ洿琛屾椂瀹為檯璇挱娆℃暟/鍒嗛挓銆傛病鏈夌湡鍊肩殑娓告垙婕旂ず鍙瘎鎾斁璐ㄩ噺锟?|
| 寤惰繜涓庡彲鐢ㄦ彁鍓嶉噺 | 璁板綍妯″瀷杈撳嚭銆佽仛鍚堬拷璁ゃ€佹挱鏀捐姹傘€佸疄闄呭彂澹般€佹柟鍚戣瘝缁撴潫涓庣湡瀹炲叆寮椂鍒伙紱鎶ュ憡璇锋眰鑷冲彂锟?P50/P95锛屼互鍙婂叆寮椂鍒诲噺鏂瑰悜璇嶇粨鏉熺殑鎻愬墠閲忋€傜敤闊抽鍥炵幆鎴栧悓姝ュ綍闊虫牳瀹炲疄闄呭彂澹帮拷?|

**鏈疆鍐崇瓥瑙勫垯锟?* 宸﹀彸鏄犲皠姝ｏ拷鏄墠鎻愩€傝仛鍚堝悗鑻ユ柟鍚戣瘝鎴柇鍑忓皯銆佷笖鍏ュ集鍓嶅惉娓呯殑宸﹀彸浜嬩欢鏁板潎鏈笅闄嶏紝淇濈暀鑱氬悎鏂规杩涘叆瀹炴椂鑱旇皟銆傝嫢鏇村畨闈欏嵈婕忓集锛屽垪鍑哄噺灏戝嚑娆℃埅鏂€佹紡鎺夊嚑涓集鍙婂搴旀椂闂存埑锛屽啀璋冩暣绋冲畾鏃堕棿鎴栫缉鐭彁绀鸿瘝銆俉indows 瀹炴満鎾斁銆佸墠鐬昏闊冲洖鏀惧拰 A/B 鏁板瓧鏈妭鍧囦负寰呮祴锟?

## 2026-12-12锝滆闊宠妭濂忕绾垮鐓т笌杞悜浼樺厛 gate

**鐘舵€侊細** 宸茬敤 Boheng 锟?60 锟?baseline 鏃ュ織瀹屾垚绂荤嚎璇婃柇锟?A/B锛涘凡瀹炵幇鍙疄鏃舵祴璇曠殑 `priority` 绛栫暐锛岀瓑寰呭疄鏈哄弽棣堛€傛湭鏂板娓告垙褰曞埗锛涙湰鏈烘湭锟?mGBA 瀹炴満璇煶鍥炴斁锛屽彧鍋氫簡鑴氭湰鑷祴鍜屽悎鎴愪簨浠跺崟娴嬶拷?

### 1. 璇婃柇锛氾拷瀹炴槸鎸囦护闂撮殧澶煭

鏃ュ織 `audio_eval/20261212_baseline_60s/events.jsonl`锛圫HA256 `30da566e锟?a1252`锛夛細

- 1,370 娆″喅绛栵紝瀹為檯 106.9 绉掞紝锟?**12.8 锟?锟?*锛涢娴嬪姩浣滃彉锟?**362 娆★紙3.4 锟?绉掞級**锟?
- baseline 鎾嚭 **363 鏉わ拷锟斤拷?*锛岀害 **203.7 锟?鍒嗛挓**锛涜姹傞棿闅斾腑浣嶆暟 **0.140 锟?*锟?
- **350/362 娆￠棿闅斿皬锟?1.5 锟?*锛岃€屽疄娴嬪畬鏁寸煭璇害 **1.62锟?.95 锟?*锛坒ull 璇嶈〃锛夛紝short 璇嶈〃锟?**1.30锟?.62 锟?*锟?
- 鍥犳 baseline 澶у鏁版柟鍚戣瘝浼氳涓嬩竴鏉℃浛鎹紱鐢ㄦ埛鍚埌鐨勨€滆繕琛屸€濇潵鑷瀬楂橀鎻愮ず涓殑灏戦噺瀹屾暣鐗囨锟?

### 2. 宸插疄鐜扮殑涓や釜鏀瑰姩

1. **`in_game_audio_demo.py` 鏈湴琛ヤ竵**锛堝浐瀹氭彁锟?`545e4d8` 涔嬪鐨勬湰鍦版敼鍔紝琛ヤ竵 `audio_eval/audio_branch_local.patch`锛夛細
   - `--state`锛氳繛鎺ュ悗鑷姩 `emu:loadStateFile` 涓€娆★紝浠嶄笉娉ㄥ叆鎸夐敭銆佷笉 STEP銆佷笉 RELEASE锟?
   - `--policy {baseline,stateful,priority}`銆乣--debounce`銆乣--vocabulary`锟?
   - `priority` gate锛氳浆鍚戠珛鍗虫挱锛涢潪杞悜鍦ㄨ浆鍚戝悗闈欓粯 0.5 绉掋€佷笖璺濅笂娆￠潪杞悜鑷冲皯 1 绉掞紱鍚屼竴鏂瑰悜 1 绉掑唴涓嶉噸澶嶏紱璇煶鏈粨鏉熸椂鏉ョ數鏂瑰悜鍏堟帓闃燂紝瓒呰繃 0.9 绉掕繃鏈熴€傚弬锟?`--min-gap/--straight-hold/--same-lock/--phrase-seconds/--queue-expiry`锟?
2. **`SupervisedLearning/audio_policy_eval.py`**锛氳锟?`events.jsonl`锛岀绾块噸锟?baseline/stateful锛屽啀锟?drop/queue/priority gate锛屾寜鐪熶汉 `player_mask` 缁熻宸﹀彸鍏ュ集瑕嗙洊銆佺洿琛岃鎾拰鎴柇锟?

### 3. 鍚屼竴锟?60 绉掓棩蹇楃殑绂荤嚎 A/B

鐪熷疄鍏ュ集浜嬩欢 45 涓紙鐪熶汉 A鈫掑乏/鍙筹級銆俙hits` 鍙ｅ緞锛氭纭柟鍚戣瘝蹇呴』鍦ㄥ叆寮墠寮€濮嬨€佸湪鍏ュ集鍓嶆挱瀹岋紝涓旀病鏈夎涓嬩竴鏉℃埅鏂紱绐楀彛涓哄叆寮墠 2.5 绉掞拷?

| 绛栫暐 | 鎾姤锟?| 鏂瑰悜鎾姤 | 鏂瑰悜/鍒嗛挓 | 浼扮畻鎴柇 | 闂撮殧涓綅锟?| <1.5s | 瀹屾暣鍛戒腑/45 | 鐩磋璇挱 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| baseline raw | 363 | 248 | 139.2 | 355 | 0.140s | 350/362 | 0/45 | 36锟?0.2/min锟?|
| stateful 0.35 full | 52 | 40 | 22.4 | 34 | 1.502s | 25/51 | 5/45 | 2锟?.1/min锟?|
| stateful 0.75 full | 26 | 20 | 11.2 | 13 | 1.634s | 12/25 | 2/45 | 0 |
| baseline + queue_dir 1.5 | 32 | 28 | 15.7 | 0 | 3.200s | 0/31 | 8/45 | 2锟?.1/min锟?|
| **priority hold0.5 lock1.0 gap1.0** | **56** | **53** | **29.7** | **0** | **1.700s** | **0/55** | **14/45** | **5锟?.8/min锟?* |

**缁撹锟?* baseline 鎸夆€滃畬鏁存挱瀹屸€濆彛寰勫疄闄呮槸 **0/45**锛屽洜涓哄嚑涔庢瘡鏉￠兘琚悗缁姹傛埅鏂紱priority 鎶婃埅鏂粠 355 闄嶅埌 0锛屽畬鏁村懡涓粠 0 鎻愬埌 14/45锛岀洿琛岃鎾粠 20.2 闄嶅埌 2.8 锟?鍒嗛挓銆傚畠浠嶄細婕忔帀澶ч儴鍒嗗叆寮紝璇存槑涓嬩竴鐡堕锟?V8 褰撳墠鍔ㄤ綔杈撳嚭涓庣湡瀹炲叆寮殑瀵归綈锛岃€屼笉鏄崟绾閫燂紱杩欑暀缁欏墠鐬绘ā锟?棰勬祴灞傘€傛寜鏈疆瑙勫垯锛宲riority 閫氳繃鈥滄埅鏂噺灏戜笖瀹屾暣鍛戒腑涓嶄笅闄嶁€濓紝鍙繘鍏ュ疄鏈鸿仈璋冿拷?

### 4. 涓嬩竴姝ユ祴璇曪紙瀹炴満 priority锟?

鍏堟墦寮€ mGBA/ROM锛屽紑濮嬬郴缁熷綍闊筹紱鍛戒护浼氳嚜鍔ㄥ姞杞藉浐瀹氬瓨妗ｏ紝**涓嶈**鍐嶆墜鍔ㄨ浇鍏ュ瓨妗ｏ拷?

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

鐪嬪埌 `Loaded fixed start state` 鍚庡啀寮€锟?60 绉掕鏃讹紝缁撴潫杈撳叆 `end`銆傜劧鍚庣绾垮鏍革細

```powershell
& $PY "E:\exchange-epfl\Machine_Learning\Project2\SupervisedLearning\audio_policy_eval.py" `
  --events (Join-Path $OUT "events.jsonl") `
  --output (Join-Path $OUT "policy_eval.json")
```

**鍙嶉鏃惰缁欙細** `priority_60s` 鐩綍銆佸綍闊炽€乣summary.json`銆乣policy_eval.json`锛屼互鍙婁富瑙傛劅鍙楋細鏂瑰悜璇嶆槸鍚﹁繕浼氳鎴柇銆佸乏鍙虫槸鍚︽姤閿欍€佺洿琛屾椂鏄惁杩橀绻佽鎶ャ€佺湡瀹炲叆寮墠鏄惁鑳藉惉鍒板畬鏁存柟鍚戙€傝嫢 priority 浠嶆紡寮紝涓嬩竴杞啀锟?`min-gap`/`same-lock`锛屾垨鏀圭敤 `future_action_k63.pt` 鐨勯鍛婃祦锟?

**浜х墿锟?*
- 绂荤嚎鑴氭湰锛歚SupervisedLearning/audio_policy_eval.py`锛孲HA256 `1624a1c3鈥b3a5b`
- 鍩虹嚎鏃ュ織鍓湰锛歚SupervisedLearning/audio_eval/20261212_baseline_60s/{events.jsonl,summary.json,speech_events.jsonl}`
- 绂荤嚎缁撴灉锛歚SupervisedLearning/audio_eval/20261212_baseline_policy_eval.json`
- 瀹炴満 priority 璇勫垎锛歚SupervisedLearning/audio_eval/20261212_priority_60s/actual_policy_eval.json`
- 鏈湴琛ヤ竵锛歚SupervisedLearning/audio_eval/audio_branch_local.patch`
- 褰撳墠 `in_game_audio_demo.py` SHA256 `cbcadbb5锟?f371f`

### 5. 瀹炴満 priority 棣栬疆缁撴灉锟?026-12-12锟?

**杩愯锟?* 218.3 绉掞拷?,795 娆″喅绛栥€佸疄闄呮挱锟?109 鏉★紙鏂瑰悜 91銆丄ccelerate 18锛夈€傛挱鎶ラ棿闅斾腑浣嶆暟 **1.775 锟?*锛屾渶锟?**1.698 锟?*锟?*0 娆￠棿锟?<1.5 锟?*锛涙寜 1.7 绉掔煭璇及绠楀彧锟?**4 娆′复鐣屾埅鏂紙3.7%锟?*锛宲riority gate 宸叉妸鈥滆璇濆お瀵嗏€濋棶棰樺熀鏈В鍐筹拷?

**浣嗘柟鍚戞彁绀鸿川閲忎粛鐒朵笉瓒筹細**

- 鐪熷疄鐪熶汉鍏ュ集浜嬩欢 102 涓紱鎸夆€滄纭柟鍚戣瘝鍦ㄥ叆寮墠寮€濮嬪苟鎾畬鈥濆彛寰勶紝鍙懡锟?**3/102**锟?
- 91 鏉℃柟鍚戞挱鎶ヤ腑锛屽彧锟?**31 锟?*涓庢渶杩戠湡瀹炲叆寮柟鍚戜竴鑷达紱**18 锟?*鐪熷疄鍏ュ集锟?2.5 绉掑唴鍑虹幇浜嗗弽鏂瑰悜鎾姤锟?
- 瀵规瘡涓湡瀹炲叆寮壘鏈€杩戠殑鈥滄纭柟鍚戔€濊闊筹紝鏃堕棿宸腑浣嶆暟 **锟?.95 锟?*锛堝嵆骞冲潎鍙湪鍏ュ集鍓嶄笉锟?1 绉掓墠寮€鍙ｏ級锛岃€岀煭璇害 1.6锟?.9 绉掞紝鏉ヤ笉鍙婂湪鍏ュ集鍓嶆挱瀹岋拷?
- 鐩磋璇挱鍙湁 **1 娆★紙0.3 锟?鍒嗛挓锟?*锛涙紡寮富瑕佷笉鏄鎾お澶氾紝鑰屾槸**寮€鍙ｅお锟?鏂瑰悜涓嶅**锟?

**璇婃柇锟?* 鐜板湪鐡堕宸蹭粠鈥滆闊宠妭濂忊€濊浆鍒扳€淰8 褰撳墠鍔ㄤ綔杈撳嚭涓庣湡瀹炲叆寮殑鏃堕棿瀵归綈鈥濄€俈8 鏄嵆鏃舵帶鍒舵ā鍨嬶紝鏈韩鍦ㄥ叆寮紑濮嬪悗鎵嶇粰鍑烘柟鍚戯紱priority gate 鍙兘閬垮厤鎴柇锛屼笉鑳芥妸鎻愮ず鎻愬墠銆備笅涓€杞簲鎶婃挱鎶ユ簮鎹㈡垚 `future_action_k63.pt`锛堢害 1.055 绉掑悗鐨勫姩浣滐級锛屼繚锟?priority gate锛屽苟鑰冭檻锟?ahead 妯″紡鍙挱宸﹀彸銆佷笉锟?Accelerate銆俙future_action` 鐨勯杞獙璇佸凡锟?18/63 宸﹀集锟?9/40 鍙冲集瀹屾暣鍛戒腑锛屼紭锟?V8 锟?12/63锟?/40锛屽€煎緱鍏堝仛绂荤嚎 ahead 娴佸啀鎺ュ疄鏃讹拷?

**鏈疆鑴氭湰鏇存柊锟?* `in_game_audio_demo.py` 鐜板湪锟?`policy/debounce/min_gap/...` 锟?`spoken_requests` 鍐欏叆 `summary.json`锛屽苟鍦ㄧ粨鏉熸椂鐢ㄦ渶缁堜簨浠跺洖锟?`speech_events.jsonl` 锟?outcome/duration锛涘綋锟?SHA256 `cbcadbb5锟?f371f`锟?

### 6. Ahead 绂荤嚎瀵圭収涓庣煭鎻愮ず璇嶏紙2026-12-12锟?

**鐩殑锟?* 鍦ㄤ笉鍔ㄥ疄鏈虹殑鎯呭喌涓嬶紝纭 `future_action_k63.pt` 鏄惁锟?V8 褰撳墠鍔ㄤ綔鏇撮€傚悎鍋氭挱鎶ユ簮锟?

**鍋氭硶锟?* 鏂板 `SupervisedLearning/audio_stream_export.py`锛屼粠 `run_09/10` 閫愬抚瀵煎嚭鏃堕棿鏈夊簭鍐崇瓥娴侊紱妯″瀷鍙 `frames[i]`锛屽鍑哄悓鏃朵繚鐣欑湡锟?`player_mask` 渚涜瘎鍒嗐€備袱娈垫祦锟?1,662 娆″喅绛栵拷?55 涓湡浜哄叆寮€傚綋鍓嶆潈锟?`bc_model_v8.pt`锛屽墠鐬绘潈锟?`future_action_k63.pt`锛坘=63锛夈€傜敤鍚屼竴 `priority` gate 瀵逛袱鏉℃祦鍋氱锟?A/B锟?

| 鎾姤锟?| 鐭鏃堕暱 | 鎾嚭 | 鏂瑰悜 | 鎴柇 | 瀹屾暣鍛戒腑/155 | 鍙嶆柟锟?| 鐩磋璇挱 |
|---|---:|---:|---:|---:|---:|---:|---:|
| V8 褰撳墠 | 1.7s | 92 | 90 | 0 | 28 | 80 | 3 |
| Ahead k63 | 1.7s | 89 | 85 | 0 | 24 | 63 | 1 |
| V8 褰撳墠 | 1.5s | 103 | 102 | 0 | 37 | 91 | 2 |
| **Ahead k63** | **1.5s** | **100** | **97** | **0** | **44** | **77** | **1** |
| V8 褰撳墠 | 1.3s | 117 | 115 | 0 | 54 | 100 | 3 |
| Ahead k63 | 1.3s | 112 | 108 | 0 | 62 | 89 | 1 |

**缁撹锟?* 鐢ㄥ畬锟?鈥淭urn left ahead锟?杩欑被 1.7 绉掔煭璇椂锛宎head 骞朵笉鑳芥彁楂樷€滄挱瀹屽啀鍏ュ集鈥濈殑鍛戒腑锛涗絾鎶婃彁绀虹缉锟?**鈥淟eft锟?鈥淩ight锟?*銆佹寜 **1.5 锟?* 璁★紝ahead 鐨勫畬鏁村懡锟?**44/155**锛岄珮锟?V8 褰撳墠锟?**37/155**锛屽悓鏃跺弽鏂瑰悜锟?91 闄嶅埌 77銆佺洿琛岃鎾粠 2 闄嶅埌 1锟?.3 绉掓洿鐭椂 ahead 涔熸洿濂斤紝浣嗗疄闄呯煭璇嶈€楁椂锟?1.42锟?.54 绉掞紝鍥犳棣栬疆锟?**1.5 锟?+ 鈥淟eft锟?鈥淩ight锟?*锛屼笉锟?Accelerate銆傚锟?1.5 绉掕鏃剁粰 `audio_policy_eval.py` 锟?`--full-seconds 1.5`锟?

**宸插疄鐜帮細** `in_game_audio_demo.py` 鏂板 `--ahead-checkpoint`銆傛寚瀹氬悗妯″瀷鎹㈡垚鍓嶇灮鏉冮噸锛屾彁绀鸿瘝鑷姩鍙樹负鐭瘝 鈥淟eft锟?鈥淩ight鈥濓紙A 涓嶆挱锛夛紝`--phrase-seconds` 榛樿 1.5锛涗粛浣跨敤鍚屼竴锟?priority gate銆傚綋鍓嶈剼锟?SHA256 `cbcadbb5锟?f371f`锛岃ˉ涓佸凡鏇存柊锟?

### 7. 涓嬩竴杞疄鏈烘祴璇曪紙ahead + short锟?

鎵撳紑 mGBA/ROM 骞跺紑濮嬪綍闊筹紝鍛戒护浼氳嚜鍔ㄥ姞杞藉瓨妗ｏ細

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

鐪嬪埌 `Loaded fixed start state` 鍚庤窇 60 绉掞紝杈撳叆 `end`銆傜劧鍚庡悓鏃惰瘎瀹為檯鎾姤涓庢ā鎷熺瓥鐣ワ細

```powershell
& $PY "E:\exchange-epfl\Machine_Learning\Project2\SupervisedLearning\audio_policy_eval.py" `
  --events (Join-Path $OUT "events.jsonl") `
  --speech-events (Join-Path $OUT "speech_events.jsonl") `
  --output (Join-Path $OUT "policy_eval.json")
```

**锟?`priority_60s` 瀵规瘮鐪嬶細** 宸叉挱鏂瑰悜璇嶆槸鍚︿粛鐒跺畬鏁淬€佸畬鏁村懡涓槸鍚︿粠 3/102 鏄庢樉涓婂崌銆佸弽鏂瑰悜鍜岀洿琛岃鎾槸鍚︽病鏈夋伓鍖栥€佸彧锟?Left/Right 鍚庢槸鍚︽洿瀹规槗鍚竻锟?*浜х墿锟?* `SupervisedLearning/audio_eval/{current_run0910,ahead_run0910}` 鍙婂悇锟?`policy_eval.json`锛沗audio_stream_export.py` SHA256 `bb45473a鈥d38e06`锟?

### 8. 寤惰繜鍓嶇灮椹鹃┒瀹為獙锟?026-12-12锟?

**鐩殑锟?* 鐢ㄦ埛瑙傚療锟?ahead 璇煶娴嬭瘯涓粡甯告挒澧欏崱姝伙紝鍏堥獙璇佷竴涓渶灏忛棴鐜亣璁撅細鎶婂墠鐬绘ā鍨嬪湪 t 鏃跺埢棰勬祴锟?t+k 鍔ㄤ綔鎺掗槦锛岀瓑妯℃嫙鍣ㄥ埌杈剧洰鏍囧抚鍐嶆墽琛岋紱V8 鍙礋璐ｉ槦鍒楀～鍏呭墠锟?warmup 鍜岄槦鍒椾负绌烘椂锟?fallback銆傝繖鏍峰彲鍒ゆ柇鈥滃欢杩熷悗鐨勫墠鐬诲姩浣溾€濇湰韬兘鍚﹀畬鎴愪竴灞€锛岃€屼笉鏄妸鏈潵鍔ㄤ綔绔嬪嵆褰撳綋鍓嶆帶鍒讹拷?

**瀹炵幇锟?* `SupervisedLearning/future_delayed_drive.py`锛圫HA256 `6799b7e9锟?36cc8`锛夛拷?
- 姣忎釜鍐崇瓥璇诲綋鍓嶅抚锛屽墠鐬绘ā鍨嬪拰 V8 鍚勬帹鐞嗕竴娆★紱鍓嶇灮鍔ㄤ綔锟?`target_frame = frame_now + delay_frames` 鍏ラ槦锟?
- 闃熷垪锟?`target_frame <= frame_now` 鐨勫姩浣滆鍙栧嚭锛屽彇鏈€鏂扮殑涓€鏉℃墽琛岋紱闃熷垪鏈氨缁垯锟?V8 鍔ㄤ綔锟?
- 榛樿 `delay_frames = checkpoint 锟?k = 63`锛涘彲锟?`--delay-frames 0/16/32` 鍋氬鐓э拷?
- 淇濈暀 0.3 绉掕浆鍚戦檺鍒讹紱鏃ュ織閫愬喅绛栬锟?`source`锛坧redictor / v8_warmup / v8_fallback锛夈€乸redictor/V8 鍔ㄤ綔銆佺洰鏍囧抚銆侀槦鍒楅暱搴﹀拰閬ユ祴锟?

**娴嬭瘯鍛戒护锛堜粠 `SupervisedLearning` 鐩綍锛夛細**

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

杩愯鍚庢寜鎻愮ず锟?mGBA 锟?**Tools > Scripting** 鍔犺浇 Lua锛涜剼鏈細鑷姩鍔犺浇瀛樻。骞跺紑濮嬮┚椹躲€傜粨鏉熷悗妫€鏌ワ細

- `log\future_delayed_k63\summary.json` 锟?`finished`銆乣max_lap/max_cp`銆乣source_counts`銆乣action_counts`锟?
- `decisions.jsonl` 涓渶鍚庝竴锟?`source=predictor` 鐨勪綅缃紝浠ュ強鍗′綇鍓嶅悗锟?`predictor_mask`/`v8_mask`/`speed`/`lap`锟?

**鍒よ锟?* 锟?`finished=true`锛岃鏄庡欢杩熷墠鐬诲姩浣滆嚦灏戣兘璺戝畬涓€灞€锛涜嫢鍗′綇涓斿崱浣忓墠宸插ぇ锟?`source=predictor`锛岄棶棰樺湪璇ュ欢杩熺瓥锟?鍓嶇灮妯″瀷锛涜嫢涓€鐩村仠锟?`v8_warmup`锛岃鏄庨槦锟?甯у彿閫昏緫鏈夎銆傝嫢 63 甯уけ璐ワ紝鍐嶈窇 `--delay-frames 32` 锟?`--delay-frames 0` 鍖哄垎鈥滃欢杩熼暱搴︹€濅笌鈥滃墠鐬绘ā鍨嬫湰韬€濄€傝繖鏄帰绱㈡€ч棴鐜紝涓嶇瓑浜庡師 V8 鎺у埗鎴栬闊抽鍛婃柟妗堢殑鎴愬姛锟?

### 9. 寤惰繜鍓嶇灮椹鹃┒缁撴灉锟?delayed-V8 瀵圭収

**瀹炴満缁撴灉锟?* 鐢ㄦ埛杩愯 `--delay-frames 63` 鍚庯紝杞﹁締缁忓父鎾炲鍗℃锛屾槑鏄句笉锟?V8銆傝娆わ拷锟借娌℃湁姝ｅ父鏀跺熬锛歚log\future_delayed_k63\summary.json` 涓嶅瓨鍦紝`decisions.jsonl` 锟?0 瀛楄妭锛屼絾鐣欎笅锟?70 寮犳瘡 15 姝ユ埅鍥俱€傛寜鎴浘鏂囦欢鍚嶇粺璁★細`predictor` 瑙﹀彂 42 寮犮€乣v8_fallback` 瑙﹀彂 28 寮犮€俧allback 寰堝锛岃鏄庤繖娆′笉鏄共鍑€鐨勨€滅函棰勬祴鍣ㄩ棴鐜€濓拷?

**鍏抽敭鍖哄垎锛氶娴嬪櫒寤惰繜 锟?V8 寤惰繜锟?*
- 鐪熸锟?delayed V8 鏄細锟?t 锟?`frame_t` 锟?V8锛屾妸 `V8(frame_t)` 鐨勭粨鏋滄帓闃熷埌 t+k 鍐嶆墽琛岋紱妯″瀷浠嶆槸鍚屼竴涓綋鍓嶅姩浣滃嚱鏁帮紝鍙槸鍔ㄤ綔鏅氫簡 k 甯э拷?
- 鐜板湪鐨勯娴嬪櫒涓嶆槸 delayed V8锛氬畠璁粌鐩爣锟?`frame_t 锟?human_action_{t+k}`锛屾槸涓€锟?*鏈潵鍔ㄤ綔鍒嗙被锟?*銆傛妸瀹冨欢锟?k 甯ф墽琛岋紝绛変簬锟?t 鏃跺埢鐨勬棫鐢婚潰棰勬祴 t+k 鐨勫姩浣滐紝鑰屼笖杞﹁締鍦ㄨ繖 k 甯ч噷锟?V8/鑷韩鍔ㄤ綔椹卞姩锛岀姸鎬佸垎甯冨凡缁忓亸绂荤ず鏁欙拷?
- 鍥犳鈥滃簲璇ュ拰 V8 澶ц嚧鐩稿綋鈥濆彧锟?delayed V8 鎴愮珛锛屽棰勬祴鍣ㄤ笉鎴愮珛锛涜楠岃瘉杩欎釜鍋囪锛屽繀椤诲崟鐙窇 `--source v8`锟?

**宸插姞鍏ュ鐓у紑鍏筹細** `future_delayed_drive.py --source {predictor,v8}`銆俙--source v8 --delay-frames 63` 鎵嶆槸鈥滄妸 V8 杈撳嚭寤惰繜锟?1 绉掆€濈殑骞插噣瀹為獙锛涜妯″紡**瀹屽叏涓嶅姞杞姐€佷笉杩愯棰勬祴锟?*锛屽彧锟?V8 鍔ㄤ綔鎺掗槦锛岄伩鍏嶅墠鐬绘帹鐞嗘嫋鎱㈠惊鐜€俙--source predictor` 鏄湭鏉ュ姩浣滄ā鍨嬬殑寤惰繜瀹為獙銆備袱鑰呴槦鍒椼€亀armup銆乫allback 鍜岃浆鍚戦檺鍒跺畬鍏ㄧ浉鍚岋拷?

**涓嬩竴姝ュ厛锟?delayed V8锟?*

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

鍒よ锟?
- 锟?delayed V8 瀹屾垚姣旇禌/鎺ヨ繎 V8锛岃锟?*寤惰繜鏈韩鍙帴锟?*锛岄棶棰樺湪棰勬祴鍣ㄨ繖涓湭鏉ュ姩浣滄ā鍨嬶紝涓嶅簲鐩存帴褰撴帶鍒跺櫒锟?
- 锟?delayed V8 涔熸挒澧欏崱姝伙紝璇存槑 1 绉掑紑鐜欢杩熸湰韬細鐮村潖鎺у埗锛岄娴嬪櫒鍙槸琛ㄧ幇鏇村樊锟?
- 鍙湁锟?delayed V8 閫氳繃鍚庯紝鎵嶅€煎緱缁х画璁ㄨ棰勬祴鍣ㄥ浣曡ˉ鍋垮欢杩燂紙渚嬪鏇寸煭 delay銆侀棴鐜缁冦€佹垨鍙湪 V8 鍚屽悜鏃朵娇鐢級锟?

**缁撹杈圭晫锟?* 鐩墠鍙兘纭畾鈥滈娴嬪櫒寤惰繜 63 甯у疄鏈洪┚椹跺け璐モ€濓紱涓嶈兘鎹鏂█鈥滀换浣曞欢杩熼兘涓嶈鈥濄€傚け璐ユ牱鏈繚鐣欙紝涓嶅啓鎴愰娴嬪櫒鍙畬璧涳拷?

### 10. 闂幆钂搁棰勬祴锟?v1锟?026-12-12锟?

**鐩爣涔︼細** [ClosedLoopPrediction.md](ClosedLoopPrediction.md)銆傜敤 V8 瀹為檯椹鹃┒鏃ュ織鏋勯€犫€滈棴鐜姸锟?锟?V8 鏈潵鍔ㄤ綔鈥濇暟鎹紝璁粌涓€涓欢杩熼娴嬪櫒锛岄獙璇佹槸鍚︽瘮浜虹被绀烘暀璁粌鐨勫紑鐜娴嬪櫒鏇寸ǔ锟?

**瀹炵幇锟?*
- `SupervisedLearning/closed_loop_build.py`锛氭壂锟?`log/drive_*` 锟?BMP 锟?`decisions.jsonl`锛屾瘡锟?BMP 浣滀负杈撳叆锛屽彇 `frame_i + 63` 闄勮繎鏈€杩戝喅绛栫殑 V8 `predicted_mask` 浣滀负鏍囩锛涙寜鏁寸洏鏃ュ織鍒掑垎銆傚緱锟?**915 锟?*锛氳锟?784銆侀獙锟?59銆佹祴锟?72锛涙爣锟?A 349銆丷ight+A 205銆丩eft+A 361锟?
- `SupervisedLearning/closed_loop_train.py`锛氬锟?`BehaviorCloningCNN`锛屼粠 V8 鍒濆鍖栵紝20 epochs锛屾寜楠岃瘉 macro-F1 閫夋ā銆備富鏉冮噸 `closed_loop/checkpoints/closed_loop_k63.pt`锛孲HA256 `cf2b95da锟?4119c2`锟?

**绂荤嚎缁撴灉锟?*

| 妯″瀷 | 楠岃瘉 macro-F1 | 娴嬭瘯 macro-F1 | 宸﹀彫锟?| 鍙冲彫锟?| 鐩磋璇姤 |
|---|---:|---:|---:|---:|---:|
| closed_loop_k63锛圴8 鍒濆鍖栵級 | 0.4766 | 0.4687 | 0.577 | 0.5625 | 0.667 |
| closed_loop_k63_scratch锛堜粠闆讹級 | 0.4774 | 0.4397 | 0.5 | 0.3125 | 0.5 |
| closed_loop_k63_unbalanced | 0.4088 | 0.3810 | 0.308 | 0.25 | 0.4 |

绂荤嚎鎸囨爣涓嶉珮锛屼笖涓绘ā鍨嬬洿琛岃鎶ュ亸楂橈紱瀹冨彧浣滀负绛涢€夛紝鏈€缁堢湅闂幆椹鹃┒锟?

**瀹炴満娴嬭瘯锛堜富妯″瀷锛夛細**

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

鑻ョ洿閬撹杞槑鏄撅紝鍐嶆妸 `--predictor` 鎹㈡垚 `.\closed_loop\checkpoints\closed_loop_k63_scratch.pt`锛屾棩蹇楃洰褰曟崲锟?`.\log\closed_loop_scratch`銆傚弽棣堟椂锟?`summary.json`銆乣decisions.jsonl` 鍜屽崱浣忎綅缃殑鎴浘锟?

**鍒よ锟?* 鑻ラ棴鐜捀棣忔ā鍨嬪畬鎴愭瘮锟?鎺ヨ繎 V8锛屼繚鐣欙紱鑻ヤ粛鎾炲锟?delayed V8 姝ｅ父锛岃鏄庝粎鎹㈣缁冨垎甯冧笉澶燂紝涓嬩竴姝ラ渶瑕佺湡锟?DAgger锛涜嫢 delayed V8 涔熷け璐ワ紝闂鍦ㄥ欢杩熸湰韬€備骇鐗╋細`closed_loop/data/closed_loop_pairs_k63.npz`銆乣closed_loop/log/*.json`銆乣closed_loop/checkpoints/*.pt`锟?

### 11. PD 闂幆棰勬祴鎺у埗锟?026-12-12锟?

**鐢ㄦ埛婢勬竻锟?* 鈥滈棴鐜€濇寚棰勬祴鍣ㄧ粰鍑烘湭鏉ュ弬鑰冿紝PD 鎺у埗鍣ㄧ敤褰撳墠鍙嶉鍘昏拷杩欎釜鍙傝€冿紝鑰屼笉鏄妸棰勬祴鍔ㄤ綔鎺掗槦锟?

**淇″彿瀹氫箟锛堝姩浣滃垎鏁颁笂锟?PD锛夛細**
- `s_future = P_future(left) - P_future(right)`锛屾潵鑷墠鐬绘ā鍨嬶紱
- `s_v8 = P_v8(left) - P_v8(right)`锛屾潵锟?V8 褰撳墠鍙嶉锟?
- `error = s_future - s_v8`锟?
- `command = s_v8 + Kp*error + Kd*(error - previous_error)`锟?
- `command > threshold` 锟?Left+A锛宍< -threshold` 锟?Right+A锛屽惁锟?A锟?
- 榛樿 `Kp=1.0, Kd=0.25, threshold=0.15`锛屽姩浣滃垎鏁板厛 EMA 骞虫粦锟?

**杈圭晫锟?* 褰撳墠閬ユ祴娌℃湁妯悜浣嶇疆/鑸悜瑙掞紝鎵€浠ヨ繖涓嶆槸鐗╃悊妯悜 PD锛涜繖鏄姩浣滄鐜囦笂鐨勫墠锟?PD 鍙嶉銆傜湡姝ｇ殑妯悜 PD 闇€瑕佸厛鍋氳溅锟?鍙傝€冪嚎妫€娴嬨€傝繖涓増鏈笉闇€瑕侀噸鏂拌缁冿紝鍙洿鎺ョ敤 `future_action_k63.pt` 锟?`closed_loop_k63.pt`锟?

**瀹炵幇锟?* `SupervisedLearning/future_pd_drive.py`锛圫HA256 `8ed8d564鈥05c84`锛夛拷?

**娴嬭瘯鍛戒护锟?*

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

鎹㈤棴鐜捀棣忔潈閲嶆椂鍙敼锟?

```text
--predictor .\closed_loop\checkpoints\closed_loop_k63.pt
--log-dir .\log\closed_loop_pd_k63
```

**璋冨弬鍏ュ彛锟?* 鐩撮亾璇浆 锟?鎻愰珮 `threshold` 鎴栭檷锟?`kp`锛涘弽搴斿お锟?锟?鎻愰珮 `kp`锛涘乏鍙虫姈锟?锟?鎻愰珮 `ema` 鎴栭檷锟?`kd`銆傚弽棣堟椂锟?`summary.json`銆乣decisions.jsonl` 鍜屽崱浣忔埅鍥撅拷?

### 12. 璺嚎 1 鐩爣涔︼細V8 + PD + 浜猴紙锟?1 Hz 璇煶寤鸿锟?

**鐘舵€佹洿鏂帮紙2026-12-13锟?*銆€涓嬫父 Agent 鍏堣 **12.9**锛屾寜鍏朵腑鐨勬搴忔墽琛岋拷?2.8 淇濈暀涓虹湡浜哄鐓у疄楠岃鑼冿拷?2.1锟?2.7 鏄棭鏈熻鎯筹紝鍏朵腑鐨勫姩浣滃樊锟?PD銆佸浐瀹氭暣绉掓挱鎶ュ拰缂烘寜閿椂鐢ㄥ缓璁唬鏇垮弽棣堝潎涓嶈繘鍏ラ粯璁ゅ疄鐜帮拷?

#### 12.1 涓€鍙ヨ瘽

V8 缁х画浣滀负鈥滄兂鎬庝箞寮€鈥濈殑鍙傝€冿紱PD 鎺у埗鍣ㄦ妸 V8 鐨勬湡鏈涘姩浣滃拰鐜╁褰撳墠瀹為檯鎸夐敭鍋氭瘮杈冿紝鐢熸垚涓€涓ǔ瀹氱殑寤鸿锛涙瘡锟?60 甯э紙锟?1 绉掞級鍚戠帺瀹舵挱锟?**Left / Right / Straight**锛岀帺瀹舵墽琛屽悗锛屼笅涓€甯ч噸鏂拌绠楋紝褰㈡垚浜哄湪鐜噷鐨勯棴鐜拷?

#### 12.2 鏁版嵁锟?

```text
frame_t
  -> V8 -> p_v8(left/right) -> r_t = P(left) - P(right)
player_mask_t锛坢GBA 褰撳墠鎸夐敭锟?
  -> y_t = +1 (left) / -1 (right) / 0 (straight)
error_t = r_t - y_t
command_t = y_t + Kp * error_t + Kd * (error_t - error_{t-1})
command_t > threshold  -> 鎾姤 "Left"
command_t < -threshold -> 鎾姤 "Right"
鍚﹀垯                    -> 鎾姤 "Straight"
鐜╁锟?-> 鎸夐敭 -> 锟?1 绉掑悗閲嶅
```

- V8 浠嶄互锟?15 Hz 鎺ㄧ悊锛屼絾**鎾姤姣忕害 60 甯т竴锟?*锛涗袱娆℃挱鎶ヤ箣闂村彧鏇存柊鍐呴儴鍒嗘暟锛屼笉杩炵画璇磋瘽锟?
- 鎸囦护璇嶅彧淇濈暀涓変釜鐭瘝锛岄伩鍏嶈闊虫埅鏂細`Left`銆乣Right`銆乣Straight`锟?
- `player_mask` 浠庡彧锟?mGBA 妗ユ帴璇诲彇锛涙病鏈夌帺瀹舵寜閿椂 `y_t=0`銆傝嫢妗ユ帴璇讳笉鍒版寜閿紝鍒欑敤涓婁竴鏉″缓璁綔锟?feedback锛屽苟鍦ㄦ棩蹇楁爣 `feedback_fallback=true`锟?
- PD 鍙傛暟榛樿鍏堝彇 `Kp=1.0, Kd=0.25, threshold=0.2`锛涘姩浣滃垎鏁板仛 EMA 骞虫粦銆傜Н鍒嗛」鏆傛椂涓嶅姞锛岄伩鍏嶇洿閬撶疮绉杞拷?

#### 12.3 涓轰粈涔堥€夎矾锟?1

- V8 宸茬粡琚獙璇佽兘瀹屾垚姣旇禌锛涜矾锟?2 鐨勯娴嬪櫒绂荤嚎鍙湁锟?0.47 macro-F1锛屽疄鏈哄欢杩熼┚椹跺け璐ワ拷?
- 1 绉掍竴娆℃洿鏂扮鍚堜汉鐨勫弽搴斿拰鐭闊虫椂闀匡紝涓嶄細鍑虹幇 15 Hz 鎾姤琚繛缁埅鏂殑闂锟?
- PD 鑳芥姂锟?V8 杈撳嚭鐨勬姈鍔紝骞跺埄鐢ㄧ帺瀹跺綋鍓嶆寜閿仛鍙嶉锛涢娴嬪櫒娌℃湁鍙嶉锛岄敊浜嗘棤娉曠籂姝ｏ拷?
- 浜虹殑鎵ц寤惰繜鏄矾锟?1 鐨勪富瑕佷笉纭畾鎬э紱PD 锟?D 椤瑰彲浠ラ儴鍒嗚ˉ鍋匡紝浣嗛渶瑕佸湪瀹炴満涓噺娴嬶拷?
- 璺嚎 2 淇濈暀涓哄锟?鍙€夋彁鍓嶉璀︼紝涓嶄綔涓轰富鏂规锟?

#### 12.4 涓庢棫瀹為獙鐨勫尯锟?

- 锟?`priority` 璇煶锛氭瘡 ~1.7 绉掍竴鏉★紝浣嗗唴瀹规潵锟?V8 褰撳墠鍔ㄤ綔锛屾病锟?PD锛屼篃娌℃湁鐜╁鎸夐敭 feedback锛涘疄鏈哄畬鏁村懡涓粛浣庯拷?
- 锟?`future_action` / `closed_loop` 寤惰繜椹鹃┒锛氭妸棰勬祴鍔ㄤ綔鎺掗槦鍚庢墽琛岋紝寮€鐜欢杩燂紝鍒嗗竷婕傜Щ锛屽凡澶辫触锟?
- 璺嚎 1锛氫笉鎺掗槦鏈潵鍔ㄤ綔锛涙瘡娆℃挱鎶ユ槸鏍规嵁褰撳墠 V8 + 褰撳墠鐜╁鎸夐敭绠楀嚭锟?*褰撳墠/涓嬩竴绐楀彛寤鸿**锛屾挱鎶ュ悗绔嬪埢杩涘叆涓嬩竴锟?feedback锟?

#### 12.5 瀹炵幇璁″垝

1. 鏂板 `SupervisedLearning/v8_pd_advisor.py`锛屽锟?`common.open_bridge`銆佸彧锟?Lua銆乣bc_model_v8.pt`锟?
2. 锟?15 Hz 璇诲抚锟?`player_mask`锛孷8 锟?`r_t`锛涘唴閮ㄦ寜 `--advice-frames 60` 鑱氬悎锛堜緥濡傚彇鏈€锟?8 涓喅绛栫殑涓綅锟?EMA锛夊悗锟?PD锟?
3. 锟?`audio_output.AudioOutput` + 鐭瘝 `Left/Right/Straight`锛涗繚璇佷袱娆℃挱鎶ヤ笉閲嶅彔锟?
4. 鏃ュ織閫愬喅绛栬锟?`frame, r_t, y_t, error, derivative, command, advice, spoken, player_mask`锛涙瘡 1 绉掔獥鍙ｈ褰曟槸鍚︽墽琛屼簡寤鸿銆佷笅涓€绐楀彛锟?V8 鏂瑰悜锟?
5. 涓€锟?60 绉掍汉宸ラ┚椹舵祴璇曪紝鍚屾褰曢煶锛涗笌锟?`priority_60s`銆乤head 鏂规瀵规瘮锟?

#### 12.6 楠屾敹鎸囨爣

- 宸﹀彸鏄犲皠姝ｏ拷锛岃闊充笉鎴柇锛涘缓璁鐜囩害 1 锟?绉掞紝涓嶈秴锟?1.2 锟?绉掞拷?
- 鐜╁鍦ㄥ惉鍒板缓璁悗鐨勪笅涓€绐楀彛鍐呭疄闄呮寜閿笌寤鸿鍚屽悜鐨勬瘮渚嬶紙follow rate锛夛拷?
- 鐪熷疄鍏ュ集鍓嶆槸鍚︾粰鍑烘纭柟鍚戯紱鐩撮亾璇姤娆℃暟/鍒嗛挓锟?
- 60 绉掑唴鏄惁鍗″銆侀€嗚銆佸湀锟?妫€鏌ョ偣鏄惁姝ｅ父鎺ㄨ繘锟?
- 涓昏锛氭槸鍚︽瘮锟?priority / ahead 鏇存竻妤氥€佹洿鍙墽琛岋拷?

#### 12.7 杈圭晫

- 杩欐槸**鍔ㄤ綔鍒嗘暟涓婄殑 PD**锛屼笉鏄拷锟藉悜浣嶏拷?鑸悜瑙掔殑鐗╃悊 PD锛涘綋鍓嶉仴娴嬫病鏈夛拷锟藉悜璇樊锟?
- V8 鍐荤粨锛屼笉閲嶆柊璁粌锛汸D 鍙皟 `Kp/Kd/threshold/EMA`锟?
- 浜虹殑鍙嶅簲寤惰繜鍜屾槸鍚﹀惉浠庡缓璁彧鑳藉疄鏈烘祴閲忥紝涓嶈兘鐢辩绾挎棩蹇椾唬鏇匡拷?
- 锟?PD 鍦ㄧ洿閬撳弽澶嶈杞紝鍏堟彁锟?`threshold`锛涜嫢鍏ュ集鍙嶅簲鎱紝鍏堟彁锟?`Kp` 鎴栫缉锟?`advice-frames`锟?

#### 12.8 鏂规澶嶆牳涓庝笅娓镐氦鎺ワ紙2026-12-13锛屽緟瀹炴祴锟?

**鎵ц寤鸿浼樺厛锟?12.2锟?2.7 鐨勯粯璁ゅ弬鏁帮拷?* 绗竴鐗堝仛鍐荤粨 V8 鐨勮闊冲壇椹撅紝鐜╁濮嬬粓鎺屾彙鎸夐敭銆傛瘡娆わ拷锟藉療鏈€鏂扮敾闈紝鍒ゆ柇鐜╁鏄惁杩橀渶瑕佹彁绀恒€傚師 PD 淇濈暀涓虹绾垮鐓с€傝楠岃瘉鐨勯棶棰樻槸锛屽姞鍏ョ帺瀹舵寜閿弽棣堝悗锛岃兘鍚﹀噺灏戦噸澶嶅拰閿欒鎻愮ず锛屽悓鏃朵繚鎸佹垨鎻愰珮瀹為檯椹鹃┒琛ㄧ幇锟?

**涓轰粈涔堝厛鏀归粯璁ゆ柟锟?*

- 浠ｅ叆 `Kp=1`锛屽緱锟?`u_t = r_t + 0.25 脳 (螖r_t 锟?螖y_t)`銆傛寜閿繚鎸佷笉鍙樻椂锛屾寜閿€煎杈撳嚭娌℃湁褰卞搷銆傝嫢骞虫粦鍚庣殑 `r=0.35` 淇濇寔涓嶅彉锛岀帺瀹朵粠鐩磋鎸変笅宸﹂敭锛宍u` 浼氫粠 0.35 闄嶈嚦 0.10銆傛寜鍘熼槇鍊硷紝姝ゆ椂鑻ユ伆閫㈡挱鎶ュ氨浼氬枈 Straight锛屼笅涓€姝ュ張鍥炲埌 Left銆傛妸瀹冨啓鎴愬洖褰掔敤渚嬨€侱 椤逛笉鑳戒繚璇佽ˉ鍋夸汉鐨勫弽搴斿欢杩燂拷?
- 锟?`priority_60s` 锟?`actual_run` 锟?102 娆＄帺瀹惰浆鍚戜簨浠朵腑浼拌锟?3 娆″悓鍚戣闊虫彁鍓嶆挱瀹屻€傝繖閲岀敤鍥哄畾 1.7 绉掍及绠楁椂闀匡紝浜嬩欢涔熺敱鐜╁鎸夐敭瀹氫箟銆傚畠鎻愮ず闇€瑕佹祴閲忔椂鏈猴紝涓嶈兘褰撴垚鐪熷疄寮亾璇嗗埆鐜囨垨鏂版柟妗堢殑瀵圭収鎴愮哗锟?

**鎸変互涓嬮『搴忔墽锟?*

1. **鍙鎺ュ叆锟?* 鍙傦拷?`external/audio-output-test/in_game_audio_demo.py` 鐨勫彧锟?Lua 锟?V8 棰勫鐞嗐€傜姝㈠啓閿€佹帴绠帮拷锟借嚜鍔ㄦ杩涖€傚 logits 锟?softmax锛屾寜 checkpoint 锟?`class_masks` 鏄犲皠 33 宸︼拷?7 鍙筹拷? 鐩磋銆傜帺瀹舵柟鍚戞寜浣嶈В鐮侊紝鍖哄垎鏉鹃敭銆佷粎 A銆佹柟鍚戦敭鍜屽弽棣堢己澶便€傜己澶便€佸乏鍙冲悓鏃舵寜銆佸抚杩囨湡鎴栨殏鍋滄椂闈欓粯骞惰褰曞師鍥犮€傜姝㈢敤涓婃寤鸿浠ｆ浛鐜╁杈撳叆锟?
2. **瀹炴椂鍒ゆ柇锛屾寜闇€鍙戝０锟?* 鐩爣锟?15 Hz锛岃褰曞疄娴嬮鐜囥€傚厛鐢ㄨ繛缁袱涓笉鍚岀殑鏂板抚鏂瑰悜涓€鑷淬€佹渶楂樻鐜囧拰棰嗗厛绗簩鍚嶇殑宸€煎潎杩囬槇鍊兼潵纭鎰忓浘銆傞槇鍊煎湪寮€鍙戞棩蹇椾笂閫夊畾骞跺喕缁撱€傜帺瀹跺凡鍚屽悜灏遍潤榛樸€傚乏鍙虫鐜囨帴杩戜笖鐩磋璇佹嵁涓嶈冻鏃朵篃闈欓粯銆備粎褰撳厛鍓嶅湪杞悜銆佺帺瀹朵粛鎸夋柟鍚戦敭锟?V8 绋冲畾鏀寔鐩磋鏃惰 Straight銆傜帺瀹舵澗閿悗涓嶈ˉ鎾€傞鐗堝彧鎻愮ず杞悜锛屾补闂ㄧ敱鐜╁绠＄悊锟?
3. **璇煶鎸変簨浠惰Е鍙戯拷?* 棰勭紦锟?Left銆丷ight銆丼traight銆傛柟鍚戝彉鍖栫ǔ瀹氬悗灏藉揩鎾姤锛屼笉锟?60 甯ф暣鐐广€傜害 1 锟?绉掍綔涓哄钩鍧囬鐜囦笂闄愶紝鐩撮亾鍏佽闀挎椂闂村畨闈欍€傚悓涓€浜嬩欢鍙彁绀轰竴娆★紝鎾墠澶嶆煡鏈€鏂板抚鍜屾寜閿€傛挱鏀炬湡闂翠笉鍙犻煶銆佷笉鎺掗槦锛岀┖闂插悗閲嶆柊鍒ゆ柇銆傝褰曢噰甯с€佹帹鐞嗐€佸€欓€夈€佹姂鍒跺師鍥犮€佽姹傚強瀹為檯鍑哄０鍜岀粨鏉熸椂闂淬€傜敤鍚屾褰曢煶鏍搁獙锛屾棤娉曟祴鍒扮殑瀛楁鐣欑┖锟?
4. **鍏堢绾块獙閫昏緫锟?* 鍚屼竴缁勭敾闈笌鎸夐敭鍥炴斁姣旇緝锟?PD銆佷粎 V8 浜嬩欢鎻愮ず銆乂8 鍔犳寜閿弽棣堛€傝嚦灏戣鐩栧垰鎸夊鏂瑰悜銆佷竴鐩存寜瀵广€佺湡瀹炲洖姝ｃ€佸乏鍙充綆缃俊搴︺€佷涪鍖呭拰鎾姤鏈熼棿鎹㈠悜銆傞獙鏀惰姹備负闆跺啓閿€侀浂鍚屽悜閲嶅鎻愰啋銆侀浂鍥犲垰鍒氱収鍋氳€岃Е鍙戠殑鍙嶅悜鎴栧洖姝ｆ彁绀恒€侀浂杩囨湡琛ユ挱銆傚洖鏀惧彧鑳介獙璇佹彁绀洪€昏緫锟?
5. **鍐嶅仛鐪熶汉瀵圭収锟?* 鍏堣窇 60 绉掓鏌ユ槧灏勩€佹寜閿鍙栧拰褰曢煶鍚屾銆傞€氳繃鍚庯紝鍚屼竴鐜╁銆佸瓨妗ｃ€佹父鎴忛€熷害銆佺敾闈㈠彲瑙佹潯浠跺拰璁惧锛屽垎鍒窇 A 鏃犺闊炽€丅 锟?V8 浜嬩欢璇煶銆丆 鍚屾牱璇煶鍔犳寜閿弽棣堛€傚缓璁寜 ABC銆丅CA銆丆AB 鍚勮窇涓€杞紝姣忓眬鍥哄畾 60 绉掓父鎴忔椂闂达紝淇濈暀鍗℃鍜屽け璐ュ眬銆侭銆丆 浠呮敼鍙樻槸鍚︿緷鎹寜閿姂鍒舵彁绀恒€傜敤鐙珛鏍囨敞鐨勫叆寮湴鏍囧垽瀹氭柟鍚戝拰鎻愬墠閲忥紝閬垮厤鎷垮彈鎻愮ず褰卞搷鐨勭帺瀹舵寜閿綔涓洪亾璺湡鍊硷拷?
6. **楠屾敹涓庡喅绛栵拷?* 閫愬眬鎶ュ憡妫€鏌ョ偣鍑€杩涘害銆佸崱澧欏拰閫嗚鏃堕暱銆佽崏鍦版椂闂村崰姣旓紙鍙祴鏃讹級銆佽锟?鍒嗛挓銆佹纭柟鍚戣瘝鍦ㄥ叆寮墠鎾畬鐨勬瘮渚嬪強鎻愬墠閲忋€傚彟鎶ュ疄闄呭嚭澹板悗 1 绉掑唴鏂板鍚屽悜鎸夐敭鐨勬瘮渚嬶紝鎺掗櫎宸叉寜瀵圭殑浜嬩欢骞跺垪鍑哄垎姣嶃€傛瘮杈冨悇缁勪腑浣嶆暟銆佽寖鍥村拰閫愯疆宸紓銆侰 锟?B 灏戣鎶ヤ笖椹鹃┒琛ㄧ幇涓嶉€€姝ワ紝鍐嶇湅 C 鐩稿 A 鏄惁鏈夐┚椹舵敹鐩娿€傚皯閲忚瘯璺戝彧浣滃垵绛涖€傝嫢浠嶆櫘閬嶅枈鏅氾紝鍏堝垎瑙ｉ噰闆嗐€佸垽鏂€佸嚭澹颁笌鍙嶅簲寤惰繜锛屽繀瑕佹椂鍐嶅崟娴嬪墠鐬婚璀︼拷?

**棣栨壒浜や粯** 涓哄彧璇诲叆鍙ｃ€佺绾垮洖褰掔粨鏋溿€佷竴锟?60 绉掔湡浜烘搷浣滆鏄庡拰鍙鍒跺懡浠ゃ€傜湡浜烘祴璇曞悗琛ヤ氦閫愬眬 `decisions.jsonl`銆乣summary.json`銆佸悓姝ュ綍闊冲拰 A/B/C 瀵规瘮琛ㄣ€傛湭瀹炴祴椤规槑纭爣涓哄緟娴嬨€傛杞笉閲嶈 V8锛屼笉灏嗚闊冲缓璁帴鍏ヨ嚜鍔ㄦ寜閿拷?

#### 12.9 褰撳墠鎵ц浠诲姟涔︼綔鍐荤粨 V8銆丷GB 閬撹矾 PD 涓庣湡浜鸿闊宠緟鍔╋紙2026-12-13锟?

**宸诧拷璁ょ殑鐩爣**銆€鐜╁鍏ㄧ▼椹鹃┒銆俈8 璇荤敾闈㈠垽鏂姩浣滐紝闃熷弸鐨勯亾锟?PD 鐙珛浼拌杞﹁締鐩稿閬撹矾鐨勪綅缃笌杞悜闇€姹傦紝鐜╁鎸夐敭鍙嶉鐢ㄤ簬鍒ゆ柇鏄惁杩橀渶瑕佹彁閱掋€傝瑙夋寔缁繍琛岋紝璇煶鏈€澶氭瘡绉掑惎鍔ㄤ竴娆帮拷锟藉厛璺戦€氱绾垮拰鍙娴嬭瘯锛屽啀锟?12.8 鍋氫笁缁勭湡浜哄鐓с€傝瀺鍚堣鍒欎负寰呴獙璇佹柟妗堬紝灏氭棤鐪熶汉鏀剁泭缁撹锟?

##### 12.9.1 宸叉煡璇佺殑鍒嗘敮涓庤瘯锟?

- 宸叉牳锟?[prediction 鍒嗘敮鍥哄畾鐗堟湰](https://github.com/epfl-thl2/MLproject2026-FSD-Full-Self-Drifting/tree/bab1c9d0ccebfbb0be517f9f21fd8f48a7c57d5b/Project2/prediction)銆傛湰鍦板彲锟?`git -C external/audio-output-test show origin/prediction:Project2/prediction/src/road_follow.py` 鏌ョ湅銆傛帴鍏ユ椂鍥哄畾鎻愪氦 `bab1c9d0ccebfbb0be517f9f21fd8f48a7c57d5b` 骞朵娇鐢ㄧ嫭绔嬬洰褰曪紝淇濈暀鐜版湁璇煶宸ヤ綔鍖哄拰鏈彁浜ゆ敼鍔拷?
- 棣栵拷?GP 锟?`src/road_edges.py` 锟?`src/road_follow.py`銆傛寜 `examples/road_race_controller.json` 瑕嗙洊 `RoadFollowConfig`锛屼紶锟?`examples/road_follow_widths.json` 锟?`half_widths` 瀛楁銆備笁鍦堥锟?`k_d=6`銆乣max_hold_decisions=40`銆乣recovery_u=0.85`銆備緷鎹鍒嗘敮 `docs/control/road_autopilot.md`锛岀涓夋鏁村満灏濊瘯棣栨鎴愬姛锛屼笁鍦堣法绾胯锟?78.9251 绉掋€佺涓€鍚嶃€佽崏鍦板抚鍗犳瘮 1.46%銆傚墠涓ゆ鍦ㄧ浜屽湀涓㈠け閬撹矾锛屾湡闂磋皟鏁磋繃鎺у埗鍣ㄣ€傛璁板綍涓嶈兘鎺ㄧ畻鍚屼竴閰嶇疆鐨勬垚鍔熺巼锟?
- **GP 妯″紡 RGB 閬撹矾 PD 鐨勬湰鏈哄鐜版祴璇曞凡瀹屾垚锛堥」鐩礋璐ｄ汉纭锛夛拷?* 涓嬫父鏃犻渶閲嶅鍗曠嫭锟?PD锛岀洿鎺ヤ粠 P0 寮€濮嬨€備笂锟?78.9251 绉掋€佺涓€鍚嶅拰 1.46% 涓虹粍鍛樺垎鏀褰曪紝鏈満鍏蜂綋鎴愮哗鏈湪姝ょ櫥璁般€俈8 锟?PD 铻嶅悎鍚庣殑鐪熶汉璇煶鏁堟灉浠嶉渶鍗曠嫭楠岃瘉锟?
- `docs/control/speed_control.md` 锟?120.26 绉掞拷?/7183 鑽夊湴甯ф潵锟?Time Trial 鐨勯€熷害鍗忚皟鏂规锛屽彟瀛樹负瀵圭収鏉愭枡銆傛湰娆℃湰鏈哄娴嬶拷璁や粎娑夊強 GP 閬撹矾 PD锟?
- **鏈満绂荤嚎妫€鏌ュ凡瀹屾垚锟?* 浠庤鎻愪氦涓存椂鍔犺浇閬撹矾妯″潡锛屼娇鐢ㄦ湰锟?V8銆傚湪 14 寮犲師锟?RGB 鏁ｅ浘涓婂垎鍒垵濮嬪寲骞惰繍琛屼袱璺紝5 寮犲緱鍒版柊椴滈亾璺娴嬶紝鍏朵腑 3 寮犱竴鏂圭洿琛屼竴鏂硅浆鍚戯拷? 寮犲乏鍙崇浉鍙嶃€傚叾锟?9 寮犳棤鏂伴矞閬撹矾瑙傛祴銆傛牱鏈惈閫嗚銆佸紓甯稿満鏅拰涓存椂鎴浘锛岄€愬紶閲嶇疆锟?D 椤规病鏈夎繛缁巻鍙诧紝浠呰瘉鏄庢帴鍙ｅ彲杩愯銆傚彟锟?`SupervisedLearning/log` 锟?1,039 锟?BMP 鍏ㄩ儴涓夐€氶亾鐩稿悓锛屼笉鑳芥仮澶嶈崏鍦伴鑹诧紝涓嶅彲鐢ㄤ綔閬撹矾 PD 楠屾敹闆嗭拷?
- **鍚堟垚閬撹矾瀹炴祴锟?* 宸﹀亸銆佸眳涓€佸彸鍋忎笁缁勯亾璺悇杩炵画杈撳叆 6 娆★紝棣栨 `u` 鍒嗗埆锟?锟?.52锟?0.02锟?0.87銆傚乏鍋忕粍杈撳嚭鐨勬寜閿簭鍒楁槸 `1,33,1,33,1,33`锛屼絾杩炵画杞悜閲忓缁堢害 锟?.52銆傝闊宠嫢璇诲彇鑴夊啿鎸夐敭锛屼細鎶婅浆鍚戜腑鐨勬澗閿棿闅旇鍒や负鍥炴锟?

##### 12.9.2 P0銆€淇璇煶鍏ュ彛鐨勫楂樺苟寤虹珛鍙娴嬪熀锟?

1. `external/audio-output-test/in_game_audio_demo.py` 锟?619 琛屼娇锟?`capture_gray(size=(160,240))`锛宍observation.resize_nearest` 鎺ュ彈鐨勬槸瀹姐€侀珮锛岃璋冪敤瀹為檯鐢熸垚锟?240銆佸 160 鐨勫浘銆俈8 锟?`frame_size=[240,160]`锛宍observation_shape=[160,240]`銆傜幇锟?CNN 鐨勮嚜閫傚簲姹犲寲鍏佽閿欒褰㈢姸閫氳繃锛屽繀椤绘樉寮忔柇瑷€銆備慨姝ｈ繘鍏ユ柊鍏ュ彛锛屾棫缁撴灉淇濈暀鍘熺増鏈爣璁帮拷?
2. 姣忔浠呴噰涓€寮犲師锟?RGB锛屾柇瑷€ `rgb.shape == (160,240,3)`锛岀洿鎺ヤ紶缁欓亾锟?PD銆傜敱璇ユ暟缁勮皟鐢ㄩ」鐩殑 `observation.rgb_to_gray`锛屾柇瑷€鐏板害锟?`(160,240)`锛岄櫎锟?255 鍚庢瀯锟?V8 寮犻噺 `[1,1,160,240]`銆備笉杞疆锛屼笉閲嶅鎴浘銆備繚鐣欑湡锟?RGB銆佸抚鍙枫€佹寜閿€佷唬娆″拰鍗曡皟鏃堕挓鏃堕棿鎴炽€傚綋鍓嶅叆鍙ｅ垎寮€锟?READ 锟?SHOT锛屾敼涓哄悓涓€鍙 Lua 鍥炶皟杩斿洖鎴浘瀵瑰簲鐨勫揩鐓э紝鎴栭獙璇佸彇鍥惧墠鍚庡抚鍙蜂笌浠ｆ鐩稿悓锛岄敊浣嶆牱鏈涪寮冨苟璁℃暟锟?
3. **绂荤嚎灏哄鍥炲綊鐨勫弬鐓э拷?*銆€宸茬敤鐩稿悓鏉冮噸 `bc_model_v8.pt`锛圫HA256 鍓嶇紑 `ed4c825717eb`锛夈€丆PU銆乪val 妯″紡锛屽湪 `run_09.npz` 锟?`run_10.npz` 涓婃瘮杈冩棫灏哄閲嶉噰鏍蜂笌鍘熺敓鐏板害锟?,662 甯т腑 671 甯у姩浣滄敼鍙橈紙40.37%锛夈€備粎璁＄湡锟?mask 灞炰簬 1/17/33 锟?1,634 甯э紝涓庡悓甯х湡浜烘寜閿竴鑷寸殑鏁伴噺锟?883锟?4.04%锛変笂鍗囪嚦 1,170锟?1.60%锛夈€傝繖鏄绾垮姩浣滀竴鑷寸巼锛屼笉鑳芥帹鏂畬璧涚巼鎴栬闊冲懡涓巼銆備慨姝ｅ悗閲嶆祴 B 锟?C锛屽巻锟?3/102 鍙綔璇婃柇鍙傝€冿拷?
4. 鍏堜氦浠樺楂樸€佸乏鍙崇鍙枫€佸悓甯с€佺己鏁版嵁娴嬭瘯鍙婁慨姝ｅ悗锟?V8 鍗曡矾鍙鍏ュ彛銆傝繛锟?RGB 鍙湪 60 绉掔湡浜鸿瘯璺戜腑鍚屾鐣欏瓨锛屼笉闇€瑕佹柊澧炶缁冩暟鎹拷?

##### 12.9.3 P1銆€鍙岃矾骞惰鍒ゆ柇锛屽厛璁板綍鍐嶅惎锟?

寤鸿鎻愪緵 `--advisor v8|road-pd|hybrid`銆乣--shadow-pd`銆乣--player-feedback on|off` 锟?`--mute`銆傞粯璁ょ敤 V8 鍙戝嚭鍊欓€夊缓璁紝PD 鍦ㄥ悗鍙拌褰曪紝涓嶅奖鍝嶇帺瀹躲€傚鐢ㄦ劅鐭ヤ笌璁＄畻妯″潡锛岀姝㈠惎鍔ㄩ槦鍙嬬殑鑷姩椹鹃┒鍏ュ彛銆侀攣姝ユˉ鎺ャ€佽彍鍗曡剼鏈€佸啓閿垨鑷姩鎺ョ锟?

| 妯″潡 | 瀹炵幇鍙婇獙锟?|
|---|---|
| V8 | 鍥哄畾鏉冮噸骞惰皟锟?eval锛屾寜 checkpoint 涓殑 `class_masks` 鏄犲皠 1 鐩磋锟?7 鍙筹拷?3 宸︺€備繚鐣欎笁绫绘鐜囧拰绗竴銆佺浜屽悕宸€笺€傜粺涓€閲囩敤鍙虫宸﹁礋锛宍s_v8=P(17)-P(33)`锛屼笌 12.2 鐨勬棫绗﹀彿鐩稿弽銆傜洿琛岄』鏈夌嫭绔嬭瘉鎹拷?|
| 閬撹矾 PD | 姣忓眬鍒涘缓涓€涓寔涔呯殑 `RoadFollower(config, half_widths)`锛岃繛缁皟锟?`update(rgb, {})`銆傞鐗堝彧鐢ㄨ瑙夋劅鐭ワ紝`terrainType` 绛夐仴娴嬩粎浣滆瘎浼帮紝娉ㄦ槑涓庣粍鍛樺惎鐢ㄨ崏鍦伴仴娴嬫仮澶嶇殑鐗堟湰鏈夊樊寮傘€傝锟?`u, fresh, mode, confidence, e_lat, target_offset, derivative, recovery, mask`銆傝闊宠鍙栬繛缁殑 `u`锛屽彸姝ｅ乏璐燂拷?|
| 鏃堕棿瀵归綈 | 閬撹矾 PD 鍘熷宸垎锟?4 娓告垙甯т负涓€姝ャ€傛寜甯у彿閲囨牱锛岃褰曞疄闄呴棿闅斻€傞噸澶嶅抚璺宠繃锛岃法灞€銆佸€掗€€銆佹殏鍋滃悗閲嶇疆銆傞鐗堝綋闂撮殧鍋忕 4 甯ф椂閲嶇疆宸垎鍘嗗彶骞舵爣璁帮紝绛夊緟杩炵画鏈夋晥甯у悗鍐嶈 PD 鍙備笌鍒ゆ柇銆傝嫢瑕嗙洊澶綆锛屽厛鏀硅繘閲囨牱鎴栫绾块獙璇佹寜瀹為檯甯у樊褰掍竴鍖栫殑宸垎銆備笉鍙湪涓㈠抚鏃剁洿鎺ュ鐢ㄥ師澧炵泭锟?|
| 鏈夋晥锟?| 浠呭厑璁歌繛缁柊椴溿€佺疆淇″害鍚堟牸鐨勮娴嬪弬涓庛€傚師鎺у埗鍣ㄥ彲娌跨敤鏃ф柟锟?40 娆★紝璇煶绂佹锟?`held` 锟?`lost_straight` 鍙戞柊寤鸿锛岀珛鍗抽€€锟?V8 鍒ゆ柇銆傚弽棣堢己澶变笌鐪熷疄鏉鹃敭鍒嗗紑澶勭悊锟?|

**绗竴鐗堣瀺鍚堥€昏緫**銆€鍏堝湪鍚屼竴娈佃繛锟?RGB 涓婅锟?V8銆侀亾锟?PD 涓庤瀺鍚堜笁涓€欓€夈€俈8 姒傜巼锟?PD 杞悜閲忓崟浣嶄笉鍚岋紝閬垮厤鐩存帴姹傚钩鍧囥€傚紑鍙戦樁娈靛厛璇曚笅鍒楄鍒欙紝鐢ㄧ嫭绔嬬墖娈碉拷瀹氬苟鍐荤粨闃堝€硷拷?

1. 涓よ矾绋冲畾鍚屽悜鏃讹拷璁よ鏂瑰悜銆侾D 璇佹嵁涓嶈冻鏃舵部鐢ㄤ慨姝ｅ悗锟?V8 瑙勫垯锟?
2. 涓よ矾鏄庯拷宸﹀彸鐩稿弽鏃舵殏缂撳彂澹帮紝涓嬩竴鏈夋晥甯ч噸鍒ゅ苟璁板綍鍐茬獊銆傝嫢涓€鏂规槑纭洿琛屻€佸彟涓€鏂规槑纭浆鍚戯紝鍗曠嫭璁板綍姝ょ被鍒嗘锛岄鐗堜害鏆傜紦銆傛寔缁啿绐佷笉绉帇娑堟伅锟?
3. V8 涓嶏拷瀹氭椂锛屼粎锟?PD 杩炵画鍙潬銆佽浆鍚戦噺瓒呰繃寮€鍙戦泦纭畾鐨勫己杞槇鍊笺€佷笖 V8 鏈槑纭敮鎸佸弽鍚戞垨鐩磋鏃跺厑锟?PD 琛ュ厖杞悜鍊欓€夈€傚崟甯у皷宄般€佸け鍘婚亾璺垨鑴夊啿闂撮殭涓嶅緱瑙﹀彂 Straight锟?
4. 鏈€鍚庢寜鐜╁鍙嶉鍐冲畾鏄惁寮€鍙ｃ€傚凡缁忓悓鍚戝氨闈欓粯銆傜ǔ瀹氬洖姝ｄ笖鐜╁浠嶅湪杞悜鎵嶈 Straight銆傝嫢杈撳叆缂哄け锛屽惎鐢ㄥ弽棣堢殑妯″紡闈欓粯骞惰褰曘€傝闊冲惎鍔ㄥ墠澶嶆牳褰撳墠鍊欓€夛紝鍙栨秷宸插け鏁堢殑璇锋眰锟?

##### 12.9.4 P2銆€瑙嗚涓庤闊冲垎寮€璋冨害

- 瑙嗚鐩爣锟?15 Hz锛屾瘡 4 涓父鎴忓抚鏇存柊涓€娆帮拷锟借闊虫挱鏀俱€佸喎鍗村拰闈欓煶鏈熼棿鐓у父鏇存柊銆備娇鐢ㄩ潪闃诲闊抽宸ヤ綔绾跨▼锛屼粎淇濈暀鏈€鏂版湁鏁堢姸鎬侊紝绂佹鍦ㄨ瑙夊惊鐜唴绛夊緟 TTS锟?
- **1 绉掓槸鐩搁偦涓ゆ瀹為檯璇煶璧锋挱鐨勬渶灏忛棿闅旓拷?* 浣跨敤鍗曡皟澧欓挓锛屼笉鎸夋暣绉掕疆璇?锟?锟斤拷绌洪棽涓斿喎鍗寸粨鏉熸椂鍙珛鍗虫挱鎶ユ湁鏁堟柊浜嬩欢銆傚墠涓€鏉″皻鏈粨鏉熸椂涓嶅緱鍙犳挱鎴栨埅鏂€傚凡杩囨湡寤鸿涓嶈ˉ鎾紝闀跨洿閬撳彲浠ュ叏绋嬪畨闈欍€備互姝ゆ浛锟?12.8 鐨勫钩鍧囬鐜囬檺鍒讹拷?
- 璁板綍閲囨牱銆佷袱璺帹鐞嗐€佸€欓€夈€佹姂鍒跺師鍥犮€佸疄闄呰捣姝㈠０鍙婄帺瀹舵寜閿彉鍖栥€傚垎鍒姤鍛婃湁澹板拰闈欓煶鏃剁殑鎺ㄧ悊 Hz銆佸抚闂撮殧鍒嗗竷銆丳D 鏈夋晥瑕嗙洊鐜囥€佸€欓€夎嚦鍑哄０寤惰繜涓綅鏁颁笌 P95銆傛寜鍚屾褰曢煶鏍稿疄璧锋挱闂撮殧锛屼笉鐢ㄨ姹傛椂闂村啋鍏呭０闊炽€傚洖褰掓祴璇曢』瑕嗙洊鎾煶涓彉鍚戙€佺帺瀹跺凡鍝嶅簲鍜岃闊抽樆濉炴椂瑙嗚浠嶆寔缁洿鏂帮拷?

##### 12.9.5 P3銆€淇濈暀涓夌粍鐪熶汉瀹為獙锛屽崟鐙垽鏂瀺鍚堜环锟?

| 缁勫埆 | 鐪熶汉鏉′欢 | 鐩殑 |
|---|---|---|
| A | 鐪熶汉鐙珛椹鹃┒锛屽叏绋嬮潤闊筹紝鍚庡彴閲囨牱 | 寤虹珛涓汉鍩虹嚎 |
| B | 淇灏哄锟?V8 浜嬩欢璇煶锛屼笉渚濇嵁鐜╁鎸夐敭鎶戝埗 | 娴嬮噺甯歌璇煶杈呭姪鏁堟灉 |
| C | 锟?B 鐩稿悓锟?V8 浜嬩欢璇煶锛屽姞鐜╁鎸夐敭鍙嶉 | 闅旂鍙嶉甯︽潵鐨勫锟?|

涓夌粍鍧囧彲鍚庡彴杩愯 PD 骞惰褰曪紝涓嶆敼鍙樹富瀹為獙鎻愮ず銆侭銆丆 锟?Straight 鍊欓€夊潎鐢卞悓涓€濂楁ā鍨嬭浆鍚戝埌鐩磋鐨勭姸鎬佽浆鎹骇鐢燂紝锟?C 渚濇嵁瀹為檯鎸夐敭鍐冲畾鏄惁鎶戝埗銆傞伒锟?12.8 锟?60 绉掕瘯璺戙€丄BC/BCA/CAB 杞崲銆佺浉鍚岃捣鐐瑰強鐙珛鍦版爣鏍囨敞銆傛姤鍛婇€愬眬缁撴灉銆佽鎶ャ€佹紡鎶ャ€佹彁鍓嶉噺鍜岃繘搴︼紝涓嶈兘闈犲叏绋嬮潤榛樿幏寰椾綆璇姤锟?

**铻嶅悎鍗曠嫭楠屾敹锟?* 绂荤嚎鍦ㄥ悓涓€鎵硅繛锟?RGB銆佸悓涓€鏍囨敞鍜岀浉鍚岄檺棰戜笅姣旇緝 V8銆丳D銆佽瀺鍚堢殑鏂瑰悜鍛戒腑銆佸弽鍚戣鎶ャ€佹紡寮€佽繃鏅氭彁绀恒€佸啿绐佸拰闄嶇骇娆℃暟銆傝嫢铻嶅悎鍑忓皯璇姤涓旀病鏈夊鍔犳紡寮垨鎭跺寲鎻愬墠閲忥紝鍐嶅畨锟?C 鐨勯厤瀵瑰娴嬶紝鍙垏锟?`v8` 锟?`hybrid`锛屼繚鎸佹寜閿弽棣堝紑鍚€佽皟鎹㈠厛鍚庨『搴忋€傚彧鏈夊疄闄呴┚椹惰繘搴︿笌鎭㈠琛ㄧ幇涓嶉€€姝ヤ笖鎻愮ず璐ㄩ噺鏀瑰杽鏃舵墠鑰冭檻鏀归粯璁ゅ€笺€傛湭鍋氶厤瀵瑰娴嬪墠锛屼笉鑳界敤 A/B/C 澹扮О PD 鎻愬崌浜嗛┚椹惰〃鐜帮拷?

**涓嬫父浜や粯椤哄簭**銆€鍏堟彁锟?P0 鍥炲綊缁撴灉鍙婇€傜敤浜庢湰锟?PowerShell 鐨勫彧璇昏瘯璺戝懡浠わ紝鍐嶄氦 P1/P2 鐨勫弻璺洖鏀惧拰鐪熶汉鎿嶄綔鍗★紝鏈€鍚庢暣锟?P3 鐨勯€愬眬鏃ュ織銆佸綍闊炽€佹寚鏍囪〃涓庢槸鍚﹀惎鐢ㄨ瀺鍚堢殑缁撹銆傜幇闃舵娌℃湁鏀瑰姩杩愯浠ｇ爜鎴栨潈閲嶏紝鐪熶汉娴嬭瘯鍜岃瀺鍚堟敹鐩婂潎寰呴獙璇侊拷?

#### 12.9.6 P0 鎵ц缁撴灉锟?026-12-13锟?

**宸蹭慨姝ｅ楂橈拷?* `external/audio-output-test/in_game_audio_demo.py` 涓嶅啀璋冪敤 `capture_gray(size=(160,240))`锛涙敼涓烘瘡娆″彧鍙栦竴寮犲師锟?RGB `(160,240,3)`锛岀敤 `observation.rgb_to_gray` 寰楀埌 `(160,240)`锛岀洿鎺ュ仛 V8 寮犻噺銆俙predict()` 鐜板湪鏄惧紡鎷掔粷 `(240,160)` 鎴栧叾瀹冮潪 `OBSERVATION_SHAPE` 杈撳叆銆傛棫缁撴灉鐩綍淇濈暀锛岀粺涓€瑙嗕负 **pre-P0**锛涙柊鏃ュ織锟?`entry_version=p0_gray240x160_single_capture`锟?

**鍚屽抚涓庣己鏁版嵁锟?* 姣忔鍙栧浘鍓嶅悗鍚勮涓€娆＄姸鎬侊紱`capture_reason()` 妫€锟?RGB 褰㈢姸銆佷唬娆″彉鍖栥€佸抚鍙峰€掗€€/鍋忓樊銆佺姸鎬佺己澶便€傞粯锟?`--max-capture-frame-skew 0`锛涗笉鍚堟牸鏍锋湰锟?`type=capture_mismatch` 骞惰鏁帮紝涓嶈繘锟?V8 鎺ㄧ悊銆傛柊锟?`--save-rgb-every N` 鍙湪鐪熶汉璇曡窇鏃朵繚瀛樺師锟?RGB PNG锟?

**绂荤嚎灏哄鍥炲綊锟?* 鏂板 `SupervisedLearning/p0_size_regression.py`锛屽湪 `run_09/10` 锟?1,662 甯т笂姣旇緝鏃у昂瀵革紙`resize_nearest(gray,(160,240))` 锟?240脳160锛変笌鍘熺敓 160脳240锟?

- 鍔ㄤ綔鏀瑰彉 **671/1,662锟?0.373%锟?*锟?
- 涓庣湡浜烘寜閿竴鑷达細鍘熺敓 **1,170/1,634锟?1.603%锟?*锛屾棫灏哄 **882/1,634锟?3.978%锟?*锟?
- 涓庝笂娓稿弬锟?883 鐩稿樊 1锛屾潵锟?mask 杈圭晫澶勭悊锛涙柟鍚戝拰閲忕骇涓€鑷达拷?
- 缁撴灉锛歚SupervisedLearning/audio_eval/p0_size_regression.json`锟?

**鍗曞厓娴嬭瘯锟?* `SupervisedLearning/p0_checks.py` 瑕嗙洊宸﹀彸鏄犲皠銆丷GB/鐏板害褰㈢姸銆佹棫 bug 褰㈢姸銆佺己 RGB銆佷唬娆″彉鍖栥€佸抚鍋忋€佺己澶辩姸鎬佸拰閿欒褰㈢姸鎷掔粷锛屽叏閮ㄩ€氳繃銆俙in_game_audio_demo.py --self-test` 涔熼€氳繃锛屽苟鏂板 `left_right_mapping` 锟?`shape_checks`锟?

**P0 棣栨鐑熸祴缁撴灉锛堝け璐ワ紝宸蹭慨澶嶅叆鍙ｏ級锟?* 2026-12-13 锟?`p0_smoke_60s` 杩愯 134 绉掞紝`decisions=0`锛宍capture_mismatches=1381`锛歚frame_skew_2=1197`銆乣frame_skew_3=178`銆乣frame_skew_4=6`銆傚師鍥犳槸鏃х殑 `SHOT` 锟?`READ` 鏄袱娆＄嫭绔嬪洖璋冿紝鎴浘鍜屽揩鐓т箣闂存帹杩涗簡 2锟? 甯э紱涓ユ牸 `--max-capture-frame-skew 0` 鎶婃墍鏈夋牱鏈兘涓㈠純銆傝鐩綍淇濈暀涓哄け璐ヨ褰曪紝涓嶄綔锟?P0 鏁版嵁锟?

**淇锟?* 鍙 Lua 鏂板 `SHOTREAD` 鍛戒护锛屽湪鍚屼竴锟?frame 鍥炶皟閲屽厛 `emu:screenshot`锛屽啀杩斿洖鍚屼竴甯х殑 `snapshot(request)`锛汸ython 锟?`capture_rgb_same_frame()` 绛夋埅鍥炬枃浠舵洿鏂板苟璇诲彇锟?RGB锛屼笉鍐嶅垎寮€锟?`READ` 锟?`SHOT`銆俙capture_reason()` 浠嶄繚鐣欙紝鐢ㄤ簬妫€锟?RGB 褰㈢姸銆佷唬娆帮拷锟藉抚鍙风己澶辩瓑锟?

**褰撳墠鍝堝笇锟?*
- `in_game_audio_demo.py` SHA256 `eb504e48锟?ff72976`锛圥1锟?
- `p0_checks.py` SHA256 `826bb948锟?84e91`
- `p0_size_regression.py` SHA256 `9cf5632f鈥897b4f`
- 鏈湴琛ヤ竵 `audio_eval/audio_branch_local.patch` 宸叉洿鏂帮拷?

**P0 澶嶆祴閫氳繃锟?026-12-13锛夛拷?* `p0_smoke_60s_v2`锟?,086 娆″喅绛栵拷?4.76 绉掋€佸疄锟?12.81 Hz锛沗capture_mismatches=0`锛屽叏锟?`capture_frame_skew=0`锛汻GB 褰㈢姸鍏ㄩ儴 `(160,240,3)`锛岀伆搴﹀叏锟?`(160,240)`锛屼唬娆″叏锟?0锛宍entry_version` 鍏ㄩ儴姝ｏ拷銆備繚瀛樹簡 73 寮犲師锟?RGB PNG銆傞潤闊虫ā锟?`spoken_requests=0` 绗﹀悎棰勬湡銆俈8 涓庡悓甯х帺瀹舵寜閿紙锟?1/17/33锛変竴锟?**712/1,018锟?9.94%锟?*锛屼笌绂荤嚎鍘熺敓鐏板害 71.60% 鍚岄噺绾с€傛棩蹇楀壇鏈細`SupervisedLearning/audio_eval/20261213_p0_smoke_v2/`銆侾0 閫氳繃锛岃繘锟?P1 鍙岃矾璁板綍锟?

#### 12.9.7 P1 鍙岃矾璁板綍宸叉帴鍏ワ紙2026-12-13锟?

**鐙珛閬撹矾 PD 宸ヤ綔鍖猴拷?* 鎸変笂娓稿浐瀹氭彁锟?`bab1c9d0ccebfbb0be517f9f21fd8f48a7c57d5b` 鍒涘缓鐙珛 worktree锛歚external/prediction-road-pd`銆備娇锟?`prediction/src/road_follow.RoadFollower`锛岄厤锟?`examples/road_race_controller.json`锛坄k_d=6, max_hold_decisions=40, recovery_u=0.85`锛夊拰 `examples/road_follow_widths.json`銆備笉鏀圭幇鏈夎闊冲伐浣滃尯鍜屾湭鎻愪氦鏀瑰姩锟?

**鏂板鍏ュ彛鍙傛暟锟?*
- `--advisor v8|road-pd|hybrid`锛岄粯锟?`v8`锟?
- `--shadow-pd` / `--no-shadow-pd`锛岄粯璁ゅ紑鍚悗锟?PD锟?
- `--player-feedback on|off`锛岄粯锟?`off`锟?
- `--mute`锛堢瓑锟?`--no-speech`锛夛紱
- `--speech-actions all|turns`锛岄粯锟?`turns`锛堥鐗堝彧鎻愮ず宸﹀彸锛夛紱
- `--pd-config`銆乣--pd-widths`銆乣--pd-direction-threshold`銆乣--pd-min-confidence`銆乣--pd-strong-threshold`銆乣--v8-margin-threshold`锟?

**V8 鍊欓€夛細** softmax 鍚庢寜 checkpoint 锟?`class_masks` 鏄犲皠锛涚粺涓€鍙虫宸﹁礋 `s_v8=P(17)-P(33)`锛屽悓鏃惰锟?top1-top2 margin锛沵argin 浣庝簬闃堝€兼椂锟?`uncertain`锛屼笉鎶婁綆缃俊鍗曞抚褰撹浆鍚戯拷?

**閬撹矾 PD锟?* 姣忓眬鎸佷箙涓€锟?`RoadFollower`锛屼互鍘熺敓 RGB 璋冪敤 `update(rgb, {})`锛堜笉锟?`terrainType`锛涢鐗堝彧瑙嗚锛夈€傝锟?`u, fresh, mode, confidence, e_lat, target_offset, derivative, recovery, mask`銆傛寜甯у彿妫€鏌ラ棿闅旓細鍋忕 4 甯ф椂閲嶇疆 `filtered`/`previous_error`/`lost` 鍜屽鏁板巻鍙诧紝`pd_streak=0`锛岀瓑杩炵画涓や釜 4 甯ч棿闅斿悗鎵嶅厑锟?PD 鍙備笌锛沗fresh=False`銆乣held`銆乣lost_straight` 鍧囦笉浜х敓鏂板€欓€夛拷?

**铻嶅悎璁板綍锟?* 鍚屾椂锟?`v8_direction`銆乣pd_direction`銆乣selected_direction`銆乣hybrid_conflict`銆乣suppressed_reason` 锟?`speech_mask`銆傞鐗堣鍒欐寜 12.9.3锛氬悓鍚戯拷璁わ紱鏄庯拷鐩稿弽鎴栦竴鏂圭洿琛屼竴鏂硅浆鍚戞殏缂擄紱V8 涓嶏拷瀹氫笖 PD 杩炵画鍙潬銆乣|u|>=strong` 鏃舵墠锟?PD锛涚帺瀹跺弽棣堝紑鍚椂锛岀帺瀹跺凡鍚屽悜鎴栨寜閿己澶卞垯闈欓粯銆傞粯锟?`advisor=v8`锛孭D 鍙褰曘€佷笉鏀瑰彉涓绘彁绀猴拷?

**P1 鐑熸祴鍛戒护锛堥潤闊筹紝鍙獙璇佸弻璺褰曪級锟?*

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

锟?60 绉掑悗杈撳叆 `end`锛屽弽锟?`summary.json` 锟?`events.jsonl`銆傞噸鐐圭湅 `v8_direction`銆乣pd_u/pd_fresh/pd_mode/pd_usable`銆乣pd_frame_delta` 鍒嗗竷銆乣pd_reset_count`銆乣hybrid_conflict`锛屼互锟?`pd_usable` 瑕嗙洊鐜囨槸鍚﹁冻澶熴€侾1 鍙獙璇佽褰曚笌鏃堕棿瀵归綈锛屼笉鍋氳锟?A/B锟?

### 13. V8+PD 鑷姩椹鹃┒鍓嶇疆楠屾敹锟?026-12-13锟?

**鍘熷洜锟?* 濡傛灉 V8+PD 鑷繁閮戒笉鑳界ǔ瀹氬紑杞︼紝灏变笉鑳借鐩蹭汉鍚畠鐨勮闊冲缓璁€傚洜姝ゅ厛鍋氱嫭绔嬬殑鍐欓敭鎺у埗瀹為獙锛岋拷锟?V8/閬撹矾 PD 闂幆鑳藉姏锛屽啀缁х画 P1 鐨勪汉绫诲湪鐜褰曘€傝瀹為獙**涓嶅睘锟?P1 鍙鍏ュ彛**锛屼袱鑰呮棩蹇楀垎寮€锟?

**鏂板鍏ュ彛锟?* `SupervisedLearning/v8_road_pd_drive.py`锛圫HA256 `02cae83c锟?5eab4`锛夛拷?
- `--mode pd`锛氬彧鐢ㄩ亾锟?PD锛屽け鏁堟椂 V8 fallback锟?
- `--mode fusion`锛歚command = w_v8*S_v8 + w_pd*u_pd`锛岄粯璁ゆ敼锟?`0.6/0.4`锛岄槇锟?0.15锟?
- `--mode v8`锛歏8 鍗曠嫭瀵圭収锟?
- `--pd-scale` 榛樿 `1.0`锛屼繚锟?`road_race_controller.json` 鐨勫垎鏀弬鏁颁笉鍙橈紱鍙湁鏄惧紡瀹為獙鎵嶇缉鏀撅紱
- `--pd-normalize-dt` 榛樿寮€鍚細甯ч棿锟?5锟? 甯ф椂锟?`4/frame_delta` 缂╂斁 `k_d`锛屼笉鍐嶆瘡姝ユ竻绌哄鏁帮紱闂撮殧 锟? 锟?>8 鎵嶉噸缃紱
- 淇濈暀 0.3 绉掕浆鍚戦檺鍒讹紱鏃ュ織璁板綍 `source`銆乣pd_u/pd_fresh/pd_mode`銆乣pd_scale`銆乣pd_effective_kd`銆佸姩浣滃拰閬ユ祴锟?

**娴嬭瘯椤哄簭锟?*

1. **鍏堣窇 PD-only**锛岋拷璁ら亾璺ā鍧楀拰璧风偣姝ｅ父锟?

```powershell
cd E:\exchange-epfl\Machine_Learning\Project2\SupervisedLearning

D:\Anaconda\python.exe .\v8_road_pd_drive.py `
  --mode pd `
  --v8 .\checkpoints\bc_model_v8.pt `
  --state "E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\mgba_start.state" `
  --max-seconds 600 --max-decisions 4000 `
  --log-dir .\log\v8_road_pd_pd_branchparams
```

2. 锟?PD-only 涓嶅啀杩囧害杞悜锛屽啀锟?**fusion**锟?

```powershell
D:\Anaconda\python.exe .\v8_road_pd_drive.py `
  --mode fusion `
  --w-v8 0.6 --w-pd 0.4 --threshold 0.15 `
  --v8 .\checkpoints\bc_model_v8.pt `
  --state "E:\exchange-epfl\Machine_Learning\Project2\ReinforceLearning\checkpoints\mgba_start.state" `
  --max-seconds 600 --max-decisions 4000 `
  --log-dir .\log\v8_road_pd_fusion_6040_branchparams
```

3. 鍙湁 V8+PD 鑳界ǔ瀹氬畬锟?鎺ヨ繎 V8锛屾墠鍥炲埌 P1 锟?60 绉掗潤闊充汉绫诲湪鐜褰曪紱鍚﹀垯鍏堣皟 PD 鏉冮噸/闃堝€兼垨鏀惧純铻嶅悎锛屼笉鐢ㄧ洸娴嬭闊筹拷?

**鍒よ锟?* 锟?`finished`銆乣max_lap/max_cp`銆乣source_counts`銆乣pd_reset_count`锛屼互锟?`decisions.jsonl` 鍗′綇鍓嶇殑 `source` 锟?`pd_u`銆侾D-only 澶辫触璇存槑閬撹矾妯″潡/璧风偣闂锛汸D-only 姝ｅ父锟?fusion 澶辫触璇存槑 V8 鏉冮噸鎴栬瀺鍚堥槇鍊兼湁闂锛涗袱鑰呴兘姝ｅ父鎵嶅€煎緱杩涘叆浜虹被鍦ㄧ幆锟?

#### 13.1 棣栬疆鎺у埗缁撴灉涓庝慨姝ｏ紙2026-12-13锛?

- **PD-only锛堟棫鐗堬紝鏈紶 terrainType锛?*锛?,894 娆″喅绛栵紝`pd=1,385`銆乣v8_fallback=509`锛涙渶鍚?lap=2銆乧p=16锛宍isGoingBackwards=24`锛屽凡缁忔帀澶?閫嗚锛屾湭瀹屾垚銆?
- **Fusion 0.4 V8 / 0.6 PD锛堟棫鐗堬級**锛氫粎 236 娆″喅绛栧悗鍗℃锛?29 娆?`isGoingBackwards`锛宭ap=0銆乧p=4銆?
- **鍏抽敭鍙戠幇锛?* 涓や釜鏃ュ織鐨?`pd_reset` 鍑犱箮姣忔閮戒负鐪燂紙PD-only 1,893/1,894锛宖usion 235/236锛夛紝鍥犱负瀹為檯甯ч棿闅旀槸 5鈥? 甯ц€屼笉鏄?4锛涢亾璺?PD 鐨?D 椤归暱鏈熻娓呯┖锛屽彧鍓╅ケ鍜岀殑 P 杈撳嚭锛宍u` 缁忓父 卤1銆?
- **鐢ㄦ埛鍒ゆ柇鎴愮珛锛?* PD 杞悜閲忓お澶э紱60% V8 + 40% PD 姣斿師鏉ョ殑 40/60 鍚堢悊銆?

**鏌ュ埌鐨勫垎鏀弬鏁帮細** `RoadFollowConfig` 榛樿 `lookahead_row=88, k_lat=.15, k_look=2, k_head=0, k_d=10, smoothing=.6, max_hold=4, deadband .08/.03, reversal .12, pulse 1, recovery .7, max_steer 5`锛涙暣鍦洪璁?`road_race_controller.json` 瑕嗙洊 `k_d=6, max_hold_decisions=40, recovery_u=.85`锛屽叾浣欐部鐢ㄩ粯璁ゃ€俙road_time_trial_controller.json` 鏄?Time Trial 鐨勪竴鍦堝弬鏁帮紝涓嶇敤浜?GP銆?

**鏃跺簭闂锛?* 鍒嗘敮鎴愬姛瀹炴満浣跨敤 `road_bridge` 閿佹锛孲TEP 鎭板ソ鍓嶈繘 4 甯э紱鎴戜滑鐨?`v8_road_pd_drive.py` 鐢ㄨ嚜鐢辫繍琛岀殑 common bridge锛屽疄娴嬮棿闅?5鈥? 甯э紝瀵艰嚧 `pd_reset` 姣忔瑙﹀彂銆丏 椤硅娓呯┖銆傚厛缂╁皬 PD 澧炵泭鏄湪琛ュ伩鎴戜滑鑷繁鐨勬椂搴忛棶棰橈紝涓嶆槸鍒嗘敮鍙傛暟鐨勯棶棰樸€?

**淇锛?* `--pd-scale` 榛樿鏀瑰洖 **1.0**锛沠usion 鏉冮噸鏀逛负 `w_v8=0.6, w_pd=0.4`锛沗--pd-normalize-dt` 榛樿寮€鍚紝鎸夊疄闄呭抚闂撮殧缂╂斁 `k_d`锛屽彧鏈夐棿闅?鈮? 鎴?>8 鎵嶉噸缃紝浠ヨ繎浼奸攣姝ヨ涓恒€?

#### 13.2 澶у集鍗℃鐨勫師鍥犱笌鑽夊湴鎭㈠淇锛?026-12-13锛?

**澶嶆祴缁撴灉锛?*
- `v8_road_pd_pd_branchparams`锛?,176 娆″喅绛栵紝567 娆?`isGoingBackwards`锛涙渶鍚?lap=2銆乧p=0锛宍terrainType=4`锛孭D `held/lost_straight`锛岃溅杈嗗湪鎺夊ご銆?
- `v8_road_pd_fusion_6040_branchparams`锛?90 娆″喅绛栵紝310 娆?`isGoingBackwards`锛涙渶鍚?lap=2銆乧p=8锛屽悓鏍峰湪鑽夊湴涓?PD 鏂瑰悜缈昏浆銆?
- 涓ゆ棣栨 `isGoingBackwards=24` 閮藉彂鐢熷湪 `terrainType=4` 闄勮繎锛涙鍓?PD `fresh` 涓㈠け锛岃繘鍏?`held`锛宍u` 浠嶄繚鎸?/ 璺冲埌 卤0.85鈥?.0銆?

**鍘熷洜锛?* 鍒嗘敮 `RoadFollower.control()` 鍦?`fresh` 鏃跺鏋?`state['terrainType']==4`锛屼細鐢ㄥ彲瑙佽矾杈?涓績绗﹀彿瑙﹀彂鎭㈠锛坄recovery_u`锛夈€傛垜浠殑鎺у埗鑴氭湰涓€鐩翠紶 `follower.update(rgb, {})`锛屾妸杩欐潯鑽夊湴鎭㈠鍏虫帀浜嗭紱缁撴灉鍦ㄧ粓鐐瑰悗鐨勫ぇ寮?鑽夊湴涓婏紝PD 澶辫矾鍚庡彧鑳戒繚鎸佹棫鏂瑰悜鎴栫洿琛岋紝V8 fallback 鍙堝凡缁忔潵涓嶅強锛岃溅杈嗗氨鎺夊ご銆?

**淇锛?*
- `v8_road_pd_drive.py` 鏂板 `--pd-use-terrain`锛岄粯璁?**寮€鍚?*锛涙帶鍒跺疄楠屾妸 `terrainType` 浼犵粰 `RoadFollower`锛屼笌鍒嗘敮 `autodrive_road` 涓€鑷淬€?
- `--pd-scale` 淇濇寔 **1.0**锛宍road_race_controller.json` 鍙傛暟涓嶅彉锛沠usion 浠?`w_v8=0.6, w_pd=0.4`锛沗--pd-normalize-dt` 浠嶅紑鍚€?
- 鏃ュ織鏂板 `pd_terrain`銆乣pd_recovery`銆?

**PD-only 缁撴灉锛堟垚鍔燂級锛?* `v8_road_pd_pd_terrain`锛?36 娆″喅绛栥€?2.80 绉掋€乣finished=true`銆乣max_lap=3`銆乣max_cp=28`銆? 娆￠€嗚锛?45 娆?PD recovery銆傝鏄庡垎鏀弬鏁?+ terrainType 鎭㈠ + 60/40 鍓嶇殑 PD-only 宸茬粡鑳藉畬鎴愪笁鍦堛€?

#### 13.3 Fusion 鎭㈠鏃佽矾澶辫触锛氬仠姝㈣瀺鍚堬紝淇濈暀 PD-only锛?026-12-13锛?

**绗簩娆℃仮澶嶆梺璺粨鏋滐紙鏇村樊锛夛細** `v8_road_pd_fusion_6040_recovery_held` 鍙窇浜?362 娆″喅绛栵紝254 娆￠€嗚锛屾渶鍚?lap=0銆乧p=16锛屾湭瀹屾垚銆俙source_counts` 涓?`pd_recovery=279`銆乣fusion=77`銆乣v8_fallback=6`銆?

**涓轰粈涔堟洿宸細** 鎭㈠鏃佽矾鎶婄粷澶у鏁版閮藉垏鎴愪簡 `pd_recovery`锛屼絾姝ゆ椂閬撹矾 PD 鐨?`u` 鏈韩鍦?卤0.85/卤1 涔嬮棿鏉ュ洖缈伙紱缁曡繃 60/40 鍚庯紝娌℃湁浠讳綍 V8 闃诲凹锛岃溅杈嗙洿鎺ヨ PD 鐨勬憜鍔ㄥ甫鐫€鎺夊ご銆傛渶鍚?10 姝?`pd_u` 浠?鈭?.85 璺冲埌 +1.0 鍙堝洖 鈭?.0锛宍executed_label` 鍦?Left/A/Right 涔嬮棿鍙嶅銆傛仮澶嶆梺璺笉鏄ǔ瀹氬櫒锛屽弽鑰屾斁澶т簡 PD 鍦ㄨ崏鍦?閫嗚鐨勬尟鑽°€?

**缁撹锛?*
- **V8+PD fusion 涓嶆垚绔?*锛氭甯歌矾娈垫病鏈夋槑鏄炬敹鐩婏紝鎾炲鍚庝篃娌℃湁缁ф壙 V8 鐨勫洖姝ｈ兘鍔涳紱涓ゆ鎭㈠鏃佽矾閮藉け璐ワ紝绗簩娆℃洿宸€?
- **PD-only + terrainType 鏄綋鍓嶅敮涓€琚疄鏈鸿瘉鏄庤兘瀹岃禌鐨勬柟妗?*锛歚v8_road_pd_pd_terrain` 836 娆″喅绛栥€?2.80 绉掋€佷笁鍦堛€? 娆￠€嗚銆?
- 涓嶅啀鍦?fusion 涓婄户缁皟鏉冮噸/鏃佽矾锛涜繖灞炰簬璐熺粨鏋溿€?

**涓嬩竴姝ワ細** 鑷姩椹鹃┒鍩虹嚎鏀圭敤
```powershell
D:\Anaconda\python.exe .\v8_road_pd_drive.py --mode pd --pd-use-terrain ...
```
鑻ヨ缁х画璺嚎 1 鐨勮闊宠緟鍔╋紝搴斾互 PD-only 浣滀负鍙傝€冩帶鍒舵簮锛屾垨鍗曠嫭姣旇緝 V8-only锛涗笉鍐嶄娇鐢?V8+PD fusion銆俙fusion_recovery` 淇濈暀涓哄疄楠屽紑鍏筹紝浣嗕笉浣滀负鎺ㄨ崘閰嶇疆銆?

#### 13.4 鎸夌敤鎴锋柟妗堟敼涓?75% PD + 25% V8锛?026-12-13锛?

**褰撳墠浠ｇ爜榛樿锛堟湰杞凡鏀癸級锛?*
- `--mode fusion`锛歚command = 0.25 * S_v8 + 0.75 * u_pd`锛岄槇鍊?0.15锛?
- `--fusion-recovery` 榛樿鍏抽棴锛堜笉鍐嶈 PD recovery 缁曡繃铻嶅悎锛夛紱
- 鏂板 `--wrongway-v8`锛岄粯璁ゅ叧闂紱寮€鍚悗 `isGoingBackwards != 0` 鏃剁洿鎺ヤ娇鐢?V8 mask锛岃 V8 璐熻矗鎾炲/閫嗚鍥炴锛屽洖鍒版甯哥姸鎬佸悗鍐嶆仮澶?75/25銆?

**鐞嗙敱锛?* PD-only 宸插疄鏈哄畬鎴愪笁鍦堬紙836 娆″喅绛栥€?2.80 绉掋€? 娆￠€嗚锛夛紝鎵€浠?PD 搴斾负涓伙紱V8 鍙綔涓?25% 寰皟銆備箣鍓?60/40 + PD recovery 鏃佽矾鏄湪 PD 宸叉憜鍔ㄦ椂杩涗竴姝ユ斁澶?PD锛屽洜姝ゆ洿宸€傜幇鍦ㄥ厛娴嬬函 75/25锛屽啀娴嬧€?5/25 + V8 閫嗚瑕嗙洊鈥濄€?

**鍏堟祴绾?75/25锛?*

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

鑻ヤ粛鍗″/閫嗚锛屽啀娴?V8 鍥炴瑕嗙洊锛?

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

褰撳墠 `v8_road_pd_drive.py` SHA256 `2431967d鈥?d0890`銆傚垽璇伙細绾?75/25 鑻ヨ兘淇濇寔 PD-only 鐨勭ǔ瀹氭€э紝浼樺厛淇濈暀锛涜嫢鍙湪閫嗚鏃跺嚭闂锛宍v8_wrongway` 鐨勬鏁板拰鏃舵満鍐嶅崟鐙皟锛屼笉瑕佸悓鏃舵敼鏉冮噸銆?

#### 13.5 绾?75/25 閫氳繃锛?026-12-13锛?

`v8_road_pd_fusion_2575` 瀹炴満缁撴灉锛?

- **finished=true**锛?44 娆″喅绛栥€?03.02 绉掋€乣max_lap=3`銆乣max_cp=28`锛?
- `source_counts`锛歚fusion=855`銆乣v8_fallback=89`锛?
- `pd_reset_count=5`锛?
- 鍔ㄤ綔锛歀eft 432 / Right 307 / A 205锛?
- `isGoingBackwards` 鍒嗗竷锛?=130銆?=748銆?6=34銆?4=32锛涚湡姝ｉ€嗚璇绘暟 66 娆★紝浣嗘渶缁堝畬鎴愪笁鍦堛€?

**缁撹锛?* `w_v8=0.25, w_pd=0.75`銆乣fusion_recovery=false`銆乣wrongway_v8=false` 鏄綋鍓嶅彲鐢ㄧ殑 V8+PD 鑷┚閰嶇疆銆俙--wrongway-v8` 娌℃湁浣跨敤锛岃鏄庣函 75/25 宸茶兘瀹屾垚锛涜嚜鍔ㄩ┚椹跺熀绾夸繚鐣欒繖涓厤缃紝涓嶅啀璋?fusion 鏃佽矾銆?

**涓嬩竴姝ワ細** 鍥炲埌浜虹被鍦ㄧ幆 P1 鐑熸祴锛堝彧璇汇€侀潤闊炽€乂8/PD 璁板綍锛夛紝纭瀹炴椂閲囬泦鍜屾寜閿鍙栵紱闅忓悗杩涘叆 P2 璇煶璋冨害鍜?P3 A/B/C銆?

#### 13.6 P1 浜虹被鍦ㄧ幆鐑熸祴缁撴灉涓?PD 瑕嗙洊淇锛?026-12-13锛?

`p1_shadow_60s`锛堜汉绫婚┚椹讹紝闈欓煶锛夛細

- 1,091 娆″喅绛栥€?5.12 绉掋€?2.82 Hz锛沗capture_mismatches=0`锛屾墍鏈?RGB `(160,240,3)`銆佺伆搴?`(160,240)`銆乣capture_frame_skew=0`锛?
- 鐜╁鎸夐敭鍒嗗竷锛欰=691銆丩eft=242銆丷ight=92銆丷elease=66锛?
- `v8_direction`锛歴traight 576銆乴eft 273銆乽ncertain 141銆乺ight 101锛?
- 閬撹矾 PD `pd_fresh=1083/1091`锛屼絾 `pd_usable` 鍙湁 **318/1091锛?9.1%锛?*锛宍pd_reset_count=464`锛?
- `speech_requests=374` 鍙槸鍊欓€夎褰曪紝`spoken_requests=0` 绗﹀悎闈欓煶棰勬湡銆?

**闂锛?* P1 鍏ュ彛浠嶆寜鈥滃抚闂撮殧蹇呴』绛変簬 4鈥濋噸缃?PD锛涘疄闄呴棿闅旀槸 4/5/6/7锛?=626銆?=218銆?=204銆?=41锛夛紝鎵€浠ヨ繎涓€鍗婃楠ら噸缃鏁帮紝`pd_streak` 寰堥毦鍒?2锛孭D `usable` 瑕嗙洊鍙湁 29%銆傝繖涓嶆槸 PD 鎰熺煡涓㈠け锛沗pd_fresh` 瀹為檯鏄?99.3%銆?

**淇锛?* `in_game_audio_demo.py` 澧炲姞 `--pd-normalize-dt`锛岄粯璁ゅ紑鍚細闂撮殧 5鈥? 甯ф椂鎶?`k_d` 鎸?`4/frame_delta` 缂╂斁锛屽苟缁х画绱 streak锛涘彧鏈夐棿闅?鈮? 鎴?>8 鎵嶉噸缃€傛棩蹇楁柊澧?`pd_effective_kd`銆傚綋鍓嶈剼鏈?SHA256 `2abe5005鈥?2cb57`銆?

**澶嶆祴閫氳繃锛?026-12-13锛夛細** `p1_shadow_60s_v2` 1,136 娆″喅绛栥€?8.61 绉掋€?2.82 Hz锛沗capture_mismatches=0`锛孯GB/鐏板害褰㈢姸鍜?`capture_frame_skew=0` 鍏ㄩ儴姝ｅ父锛沗pd_fresh=1,100`銆乣pd_usable=1,097锛?6.6%锛塦銆乣pd_reset_count=1`锛涚帺瀹舵寜閿垎甯?A=731銆丩eft=248銆丷ight=88銆丷elease=57锛堝彟鏈?12 鏉″悓鏃舵寜/寮傚父閿紝宸茶褰曪級锛涢潤闊?`spoken=0`銆侾1 閫氳繃銆?

**PD 鏂瑰悜瑕嗙洊锛?* `pd_direction` left 565銆乺ight 444銆乻traight 88銆乽ncertain 39锛沄8 `uncertain` 160銆侾1 鍙獙璇佽褰曪紝涓嶈瘎浠锋彁绀轰紭鍔ｃ€?

**涓嬩竴姝ワ細P2 璇煶璋冨害銆?* 瑙嗚缁х画绾?15 Hz锛涜闊虫渶蹇?1 绉掑惎鍔ㄤ竴娆★紝鎾斁鏈熼棿涓嶅彔闊?涓嶆埅鏂紝鍙繚鐣欐渶鏂版湁鏁堝€欓€夛紱璁板綍鍊欓€夆啋璧锋挱銆佽捣鎾棿闅斿拰鐜╁鎸夐敭鍙樺寲锛屽啀鍋?P3 A/B/C銆?

#### 13.7 P2 璇煶璋冨害宸插疄鐜帮紙2026-12-13锛?

**瀹炵幇锛?* `in_game_audio_demo.py` 鏂板 `--scheduler {legacy,p2}`锛岄粯璁?`p2`锛沗AdviceScheduler` 鍋氶潪闃诲璋冨害锛?
- 鐩搁偦涓ゆ瀹為檯璧锋挱鑷冲皯 `--speech-min-interval 1.0` 绉掞紱
- 鎾斁鏈熼棿涓嶅彔闊炽€佷笉鎴柇锛涙柊鍊欓€夊彧瑕嗙洊 pending锛屼笉鎺掗槦锛?
- 鍊欓€変笌涓婃宸叉挱鐩稿悓鍒欓潤榛橈紱鏃犲€欓€?闈欓煶/杩囨湡涓嶈ˉ鎾紱
- 浣跨敤鐭瘝 `Left / Right / Straight`锛岄粯璁?`--speech-actions turns`锛岀洿閬撳彲闀挎湡瀹夐潤锛?
- 瑙嗚寰幆涓嶇瓑寰?TTS锛涜褰?`scheduler_reason`銆乣audio_active`銆佸€欓€夈€佽捣鎾拰缁撴潫鏃堕棿銆?
- `SupervisedLearning/p2_checks.py` 瑕嗙洊鏈€鐭棿闅斻€乥usy 闃诲銆侀噸澶嶅€欓€夈€佹棤鍊欓€夈€佹挱鏀句腑瑙嗚缁х画鏇存柊锛屽叏閮ㄩ€氳繃銆?
- `SupervisedLearning/p2_audio_stats.py` 缁熻鎺ㄧ悊 Hz銆佸抚闂撮殧銆丳D 瑕嗙洊鐜囥€佽捣鎾棿闅斻€佸€欓€夆啋璧锋挱寤惰繜銆乫ollow rate銆佹挱鏀句腑瑙嗚鏄惁缁х画銆?

褰撳墠 `in_game_audio_demo.py` SHA256 `18eb9762鈥?3c32d`銆?

**P2 娴嬭瘯鍛戒护锛圔 缁勶細V8 浜嬩欢璇煶锛屼笉渚濇嵁鐜╁鎸夐敭鎶戝埗锛夛細**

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

璺戝畬 60 绉掕緭鍏?`end`锛岀劧鍚庯細

```powershell
& $PY "E:\exchange-epfl\Machine_Learning\Project2\SupervisedLearning\p2_audio_stats.py" `
  --events (Join-Path $OUT "events.jsonl") `
  --speech-events (Join-Path $OUT "speech_events.jsonl") `
  --output (Join-Path $OUT "p2_stats.json")
```

閲嶇偣鐪嬶細`speech_intervals.min >= 1.0`銆乣speech_outcomes` 鏃?cancelled銆乣vision_during_speech.active_hz` 鏄惁浠嶆帴杩?12鈥?3 Hz銆乣scheduler_reasons` 涓?`busy/cooldown` 鏄惁鍚堢悊銆侾2 閫氳繃鍚庡啀鍋?C 缁勶細`--advisor hybrid --player-feedback on`銆?

#### 13.8 P2 B 缁撴灉涓?WAV 棰勭紦瀛?C 缁勯厤缃紙2026-12-13锛?

**P2 B 瀹炴祴锛坄p2_v8_60s`锛夛細**
- 937 娆″喅绛栥€?3.08 绉掋€?2.82 Hz锛?9 鏉℃挱鎶ワ紙Left 10銆丷ight 9锛夈€?
- `speech_intervals`锛歮edian 2.63 绉掋€乵in 1.50 绉掋€佹棤 <1 绉掋€?
- `scheduler_reasons`锛歚duplicate=511`銆乣no_candidate=393`銆乣busy=14`銆乣spoken=19`銆?
- `candidate_to_speech` median 5.7 ms銆丳95 19.6 ms锛氳皟搴﹀櫒涓嶆槸寤惰繜鏉ユ簮銆?
- 鎾斁鏃惰瑙?`active_hz=5.26`锛岄潤闊?`idle_hz=7.87`锛歅owerShell TTS 浠嶅湪鎶㈣祫婧愩€?
- V8 鏂瑰悜 straight 296銆乽ncertain 97锛汸D left 564銆乺ight 252銆侭 缁勫彧鍚?V8锛屾墍浠?PD 宸茶瘑鍒殑杞悜娌℃湁鎾€?

**璇婃柇锛?*
- 1 绉掓槸**鏈€灏忚捣鎾棿闅?*锛屼笉鏄浐瀹氳妭鎷嶏紱鏃?PowerShell 璇煶鏈韩 1.4鈥?.6 绉掞紝涓嶈兘鍙犻煶锛岄棿闅旇嚜鐒?1.5鈥?.6 绉掋€?
- 鈥滆杞簡浣嗘病璇磋瘽鈥濅富瑕佹槸 B 缁勫彧淇?V8锛汣 缁勫繀椤荤敤 `--advisor hybrid`銆?
- 鎾斁鏃舵帹鐞嗘帀鍒?5.26 Hz 鏄瘡鏉¤闊冲惎鍔ㄤ竴娆?PowerShell 閫犳垚鐨勩€?

**宸插疄鐜帮細** `CachedWavSpeech` 棰勭紦瀛?Left/Right/Straight 鍒?`output/tts_cache/*.wav`锛岀敤 `winsound` 寮傛鎾斁锛涘惎鍔ㄦ椂棰勭敓鎴愶紝涔嬪悗鎾斁涓嶅啀鍚姩 PowerShell銆?00 WPM 涓嬪疄娴?clip 鏃堕暱绾?Left 0.724 s銆丷ight 0.644 s銆丼traight 0.764 s锛泂cheduler 浼氳嚜鍔ㄧ敤鏈€闀?clip 璁剧疆 busy 鏃堕棿銆傛柊澧?`--speech-repeat-seconds`锛屽彲閫夐噸澶嶅悓涓€鏂瑰悜锛堥粯璁?0锛孋 缁勭敤 1.2 绉掑姞蹇挱鎶ラ鐜囷級銆傚綋鍓嶈剼鏈?SHA256 `67c7e030鈥?bb84e`銆?

**C 缁勬祴璇曞懡浠わ紙hybrid + 鐜╁鍙嶉 + WAV 缂撳瓨锛夛細**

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

璺?60 绉掑悗 `end`锛岀敤鍚屼竴 `p2_audio_stats.py` 缁熻銆傞鏈燂細璧锋挱闂撮殧绾?1.0鈥?.5 绉掋€佹挱鏀炬椂鎺ㄧ悊 Hz 鎺ヨ繎闈欓煶銆丳D 鐨勫乏鍙冲€欓€夎兘杩涘叆鎻愮ず锛涜嫢鐩撮亾璇挱 Straight 澶锛屽啀鎶?`--speech-actions` 鏀瑰洖 `turns`銆?

#### 13.9 C 缁勭粨鏋滀笌鈥滄病鏈?Accelerate鈥濅慨澶嶏紙2026-12-13锛?

**C 缁勫疄娴?`p2_c_hybrid_60s`锛?*
- 1,108 鍐崇瓥銆?6.46 绉掋€?2.81 Hz锛?9 鏉℃挱鎶ワ紝鍏ㄩ儴 completed銆?
- 璇煶锛歀eft 33銆丷ight 26銆?*Accelerate 0**銆?
- 璧锋挱闂撮殧 median 1.344 绉掋€乵in 1.008 绉掋€?1 绉?0锛沇AV 鏃堕暱 0.64鈥?.72 绉掋€?
- 鎾斁鏃惰瑙?6.05 Hz锛岄潤闊?7.05 Hz锛涙瘮 B 缁?5.26 Hz 鏄庢樉鏀瑰杽銆?
- `scheduler_reasons`锛歚no_candidate=667`銆乣duplicate=291`銆乣busy=72`銆乣spoken=59`銆乣cooldown=19`銆?
- `follow_rate=25/59=0.424`锛汸D usable 684/1108 (61.7%)銆?

**娌℃湁 Accelerate 鐨勫師鍥狅細**
- 鏃?hybrid 瑙勫垯鎶?`v8_direction == "straight"` 鎴?`pd_direction == "straight"` 涓€寰嬫敼鎴?`uncertain`銆?
- 浜嬩欢缁熻锛歚selected_direction` 鍙湁 uncertain 498銆乴eft 361銆乺ight 249锛?*straight 0**锛泂cheduler 姘歌繙鎷夸笉鍒?mask 1锛屾墍浠ヤ笉鍙兘鎾姤銆?
- 鍚屾椂 mask 1 鐨勬枃鏈師鏉ュ彨 `Straight`锛屼笉鏄敤鎴疯鐨?`Accelerate`銆?

**宸蹭慨澶嶏細**
- 鎶藉嚭 `hybrid_direction()`锛歏8 鐩磋涓?PD 涓嶆槸寮鸿浆鍚?鈫?`straight`锛汸D 寮鸿浆鍚?鈫?PD 鏂瑰悜锛汸D 鐩磋涓?V8 宸﹀彸 鈫?淇濈暀 V8 杞悜锛沄8/PD 宸﹀彸鍐茬獊 鈫?`uncertain`銆?
- mask 1 鏂囨湰鏀逛负 `Accelerate`锛學AV 棰勭紦瀛樺鍔?`Accelerate`锛?00 WPM 涓?0.824 绉掞級銆?
- 鐢?C 缁勫巻鍙蹭簨浠跺洖鏀炬柊瑙勫垯锛?,108 娆″喅绛栦腑 **124 娆′細閫?straight/Accelerate**锛泂elected 鍙樹负 left 482銆乺ight 313銆乽ncertain 189銆乻traight 124銆?
- `p2_checks.py` 澧炲姞 hybrid 鏂瑰悜娴嬭瘯锛屽叏閮ㄩ€氳繃锛涘綋鍓?`in_game_audio_demo.py` SHA256 `67c7e030鈥?bb84e`銆?

**涓嬩竴杞?C 缁勶細** 鐢ㄥ悓涓€鍛戒护閲嶈窇锛屽缓璁緭鍑虹洰褰?`p2_c_hybrid_accel_60s`锛涢噸鐐圭湅 `speech_texts` 鏄惁鍑虹幇 `Accelerate`锛屼互鍙婂乏鍙虫彁绀烘槸鍚︿粛鍙婃椂銆?

#### 13.10 鏂?C 缁勫娴嬶細Accelerate 浠嶅亸灏戯紝缁х画淇锛?026-12-13锛?

**`p2_c_hybrid_accel_60s` 缁撴灉锛?*
- 1,177 鍐崇瓥銆?1.83 绉掋€?2.82 Hz锛?7 鏉℃挱鎶ワ紝鍏ㄩ儴 completed銆?
- 璇煶锛歀eft 36銆丷ight 26銆?*Accelerate 15**锛堝凡浠?0 鍙樻垚 15锛屼絾鍙崰 19%锛夈€?
- 璧锋挱闂撮殧 median 1.094 绉掋€乵in 1.005 绉掋€?1 绉?0銆?
- 鎾斁鏃惰瑙?7.40 Hz锛岄潤闊?5.42 Hz锛沇AV 鍚庣姝ｅ父銆?
- `selected_direction`锛歭eft 521銆乺ight 323銆乽ncertain 199銆乻traight 134銆?
- `scheduler_reasons`锛歚duplicate=435`銆乣no_candidate=383`銆乣busy=238`銆乣spoken=77`銆乣cooldown=44`銆?
- `follow_rate=25/62=0.403`锛汸D usable 744/1,177 (63.2%)銆?

**涓轰粈涔?Accelerate 浠嶅皯锛?*
- 鏂拌鍒欒 PD 寮鸿浆鍚戣鐩栦簡 V8 鐩磋锛?46 娆?V8 straight 涓紝绾?213 娆?PD 寮鸿浆鍚戯紝鏈€缁堝彧鏈?134 娆￠€?straight銆?
- 杩欐鏃ュ織閲岋紝V8 straight + PD 寮鸿浆鍚戞椂锛岀帺瀹跺疄闄呭姩浣滄槸 straight 163 娆°€乴eft 17銆乺ight 19銆乺elease 14锛?*PD 寮鸿浆鍚戝鏁版槸璇姤**锛屾妸鏈 Accelerate 鐨勭墖娈垫敼鎴愪簡杞悜鎻愮ず銆?
- scheduler 鐨?busy/cooldown/duplicate 鍙堟尅鎺変竴閮ㄥ垎 straight 鎻愮ず锛屾墍浠ュ彧鍓?15 娆?Accelerate銆?

**鍐嶆淇锛?*
- hybrid 鏀逛负**浼樺厛淇′换 V8 鐨?straight**锛歏8 鐩磋鏃剁洿鎺ラ€?`straight`锛屼笉鍐嶈 PD 寮鸿浆鍚戣鐩栵紱PD 寮鸿浆鍚戝彧鍦?V8 涓?`uncertain` 鏃舵帴绠°€?
- 淇濈暀锛歏8/PD 鍚屼负宸﹀彸涓斿悓鍚?鈫?璇ユ柟鍚戯紱宸﹀彸鐩稿弽 鈫?`uncertain`锛汸D straight + V8 宸﹀彸 鈫?淇濈暀 V8 杞悜銆?
- 鍘嗗彶 C 鏃ュ織鍥炴斁锛歴elected 鍙樹负 left 389銆乻traight 347銆乺ight 242銆乽ncertain 199锛涙寜 scheduler 妯℃嫙绾?82 鏉℃挱鎶ワ紝鍏朵腑 **Accelerate 31**銆丩eft 31銆丷ight 20銆?
- `p2_checks.py` 鍏ㄩ儴閫氳繃锛涘綋鍓?`in_game_audio_demo.py` SHA256 `0938804b鈥92973`銆?

**涓嬩竴杞細** 浠嶇敤 C 鍛戒护閲嶈窇锛屾柊鐩綍寤鸿 `p2_c_hybrid_accel2_60s`锛涜繖娆″簲璇ヨ兘鏄庢樉鍚埌 Accel锛屽悓鏃?PD 浠嶅彧鍦?V8 涓嶇‘瀹氭椂琛ヨ浆鍚戙€?

#### 13.11 C 缁勭涓夎疆锛氬墠杩涜繃澶氥€佸彸杞鎶ヤ慨姝ｏ紙2026-12-13锛?

**`p2_c_hybrid_accel2_60s` 缁撴灉锛?*
- 1,486 鍐崇瓥銆?16.02 绉掋€?2.81 Hz锛?4 鏉℃挱鎶ワ紝鍏ㄩ儴 completed銆?
- 璇煶锛欰ccelerate 33銆丩eft 34銆丷ight 27銆?
- 璧锋挱闂撮殧 median 1.178 绉掋€乵in 1.005 绉掋€?1 绉?0銆?
- `follow_rate=37/61=0.607`锛汸D usable 1,022/1,486 (68.8%)銆?
- `selected_direction`锛歭eft 537銆乺ight 399銆乻traight 369銆乽ncertain 181銆?

**鐢ㄦ埛鍙嶉锛?*
- Accelerate 浠嶇劧澶銆?
- 鏈夋椂鏈潵璇ュ乏杞紝鍗存姤浜?Right銆?

**鏃ュ織鍘熷洜锛?*
- 33 娆?Accelerate 涓紝10 娆＄帺瀹跺凡缁忔寜鐫€ A锛?0 娆＄帺瀹舵鍦ㄥ乏杞紝8 娆℃鍦ㄥ彸杞紝鍙湁 5 娆＄帺瀹跺浜?release锛涘凡缁忓湪鍓嶈繘鎴栬浆寮椂鍐嶆姤 Accelerate 寰堝惖涓斿鏄撹瀵笺€?
- Right 鎾姤 27 娆′腑锛?4 娆＄帺瀹跺綋鏃跺湪鎸?A锛? 娆＄帺瀹跺凡缁忓湪宸﹁浆锛涙湁 1 娆?Right 鍚?1 绉掔帺瀹跺疄闄呭乏杞€?
- V8 uncertain + PD 寮哄彸杞椂锛孷8 鐨?top class 鍏跺疄鏄?A锛汸D 瑕嗙洊閫犳垚浜嗏€滄湰璇ュ乏杞嵈鎶ュ彸杞€濈殑妗堜緥涔嬩竴銆?

**鏈疆淇锛?*
- `player_feedback=on` 鏃讹紝`straight` 鍊欓€夊湪鐜╁宸叉寜 A 鎴栨鍦ㄥ乏鍙宠浆鏃堕潤榛橈紝涓嶅啀閲嶅鎶?Accelerate銆?
- 鐜╁姝ｅ湪宸?鍙宠浆鏃讹紝涓嶅啀鎾姤鐩稿弽鏂瑰悜锛岄伩鍏嶁€滄垜鍦ㄥ乏杞畠鍗存姤鍙宠浆鈥濄€?
- `hybrid_direction()` 澧炲姞 V8 top class锛歏8 uncertain 涓?top 鏄?straight 鏃讹紝涓嶈 PD 寮鸿浆鍚戣鐩栵紱top 涓?PD 鐩稿弽鏃跺垽鍐茬獊銆?
- 鍘嗗彶鏃ュ織鍥炴斁锛氱害 82 鏉℃挱鎶ワ紝**Accelerate 5**銆丩eft 42銆丷ight 35锛汚ccelerate 鍙湪鐜╁鏉惧紑 A 鏃跺嚭鐜般€?
- `p2_checks.py` 鍏ㄩ儴閫氳繃锛涘綋鍓?`in_game_audio_demo.py` SHA256 `e19991cb鈥?fe3b`銆?

**涓嬩竴杞細** 鏂扮洰褰曠敤 `p2_c_hybrid_accel3_60s`銆傝繖娆￠噸鐐圭‘璁?Accelerate 鏄庢樉鍑忓皯銆佸乏杞椂涓嶅啀鎶ュ彸杞紱鑻ヨ寰?Accel 澶皯锛屽彲鍐嶅崟鐙斁瀹解€滃凡鎸?A 鏃堕潤榛樷€濊繖涓€鏉°€?

#### 13.12 鍥炴粴鐜╁鎸夐敭鎶戝埗锛?026-12-13锛?

- 鐢ㄦ埛鎸囧嚭 13.11 鐨勪袱鏉′慨姝ｄ笉鎴愮珛锛氭祴璇曡€呮槸瑙嗗姏姝ｅ父鐜╁锛屾寜閿弽鏄犵殑鏄粬鐪嬪埌璧涢亾鍚庣殑鎿嶄綔锛涚洸浜虹敤鎴风湅涓嶅埌璧涢亾锛屼笉鑳界敤鐜╁瀹為檯鎸夐敭鍘绘姂鍒惰闊炽€?
- 宸插洖婊氾細
  - 涓嶅啀鍥犱负鐜╁宸叉寜 A 鎴栨鍦ㄨ浆寮€岄潤榛?Accelerate锛?
  - 涓嶅啀鍥犱负鐜╁姝ｅ湪宸?鍙宠浆鑰岄潤榛樼浉鍙嶆柟鍚戞彁绀恒€?
- 淇濈暀鍘熸湁 `player_feedback=on` 琛屼负锛氱帺瀹跺凡鍚屽悜杞集鏃堕潤榛樺悓涓€鎻愮ず锛沗player_missing` 闈欓粯銆?
- 淇濈暀 `hybrid_direction()` 鐨?V8 top class 淇濇姢锛歏8 uncertain 涓?top 鏄?straight 鏃朵笉璁?PD 寮鸿浆鍚戣鐩栵紱top 涓?PD 鐩稿弽鏃跺垽鍐茬獊銆?
- 褰撳墠 `in_game_audio_demo.py` SHA256 `7c0c6082鈥?a0893`锛沗p2_checks.py` 閫氳繃銆?

#### 13.13 训练 normal/recover 状态头（2026-12-13）

**数据：**
- 直接用 V8 的 `demonstrations/run_*.npz` 和 `recovery_*.npz`；共 19 个 run、10,411 帧。
- 状态头输入只用 `frames`，并取当前帧 + 上一帧的冻结 V8 特征（3072×2）；telemetry 只用来打标签，不进入模型。
- 标签先按 run 定义：`run_*.npz=normal`，`recovery_*.npz=recover`。
- train：run_01–08 + recovery_01–05；val：run_09/10 + recovery_06；test：run_11/12 + recovery_07。按 run 切分，无相邻帧泄漏。

**模型/训练：**
- `SupervisedLearning/src/state_head.py`：LayerNorm + 256 隐层 MLP，二分类。
- `SupervisedLearning/state_train.py`：冻结 V8 backbone，提取当前/上一帧特征，AdamW + 类别权重，按 val AP 早停。
- 训练样本 6,992（recover 393，normal 6,599），best epoch 20，阈值在 val 上选 0.10。

**测试结果（recovery_07 + run_11/12）：**
- AUROC 0.9942，AP 0.8822。
- 阈值 0.10：recall 0.9437（67/71）、precision 0.67、FPR 0.0203（33/1,622）。
- val：AUROC 0.9722、AP 0.8002、recall 0.7031、FPR 0.0048。
- `state_checks.py` 通过：recovery_07 前 16 帧全部超阈值，run_11 为 0 帧。

**产物：**
- checkpoint：`SupervisedLearning/checkpoints/state_head_v1.pt`，SHA256 `f33b289d…b96873`。
- 指标：`SupervisedLearning/log/state_head_v1.json`。
- 注意：当前 recover 标签是 run 级别，recovery run 中高速帧也算 recover；下一步可再用 `speed/cp/lap/terrain/isGoingBackwards` 做窗口标签，区分“撞墙/卡住/已恢复”。状态机集成时仍需滞回和最短持续时间。
