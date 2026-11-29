# To Unity Workbench v0.4.0

Unityプロジェクトにゲーム開発用のC#・Prefab・サンプルシーンを追加するローカルデスクトップアプリです。テンプレートの生成、プレビュー、ZIP保存はUnityを起動せずに利用できます。

## Windowsで起動

1. ZIPを展開し、Python 3.10以上（Tkinter付き）を用意します。
2. `start-windows.bat` をダブルクリックします。PowerShellからは `py -3 app.py` でも起動できます。
3. 最初はUnity Hubでサンプル用の **3D** プロジェクトを作ります。対象を閉じてから、アプリでプロジェクトのルートを選びます。
4. 「時の回廊｜エリア別バトル」または使いたいテンプレートを選びます。プロジェクトのUnityバージョンに対応する `Unity.exe` を指定します。Unity Hubの標準インストール先にあれば自動で入力されます。
5. テンプレートのC#と生成先を確認し、**シーン・Prefabを自動生成**を押します。
6. 終了後にプロジェクトを開き、「生成先」タブの最初の `.unity` を開いて Play を押します。既存4テンプレートの入力方式は Project Settings → Player → Active Input Handling で **Input Manager (Old)** または **Both** を使用します。

Pythonパッケージの追加インストールは不要です。macOS/LinuxではTkinter付きPythonの `python3 app.py` で起動する構成です。初回のUnityバッチ実行ではプロジェクトのインポートとライセンス確認に時間がかかる場合があります。

| テンプレート | サンプルの内容 | 主な操作 |
| --- | --- | --- |
| 縦シューティング | プレイヤー、敵のスポナー、弾と敵のPrefab | WASDまたは矢印、Spaceで発射 |
| 横シューティング | 右方向への発射、敵のスポナー、弾と敵のPrefab | WASDまたは矢印、Spaceで発射 |
| カートレース | 走行用の床、カート、ブースト用アイテムボックス | WASDまたは矢印、Shiftでドリフト |
| スローライフの村 | 広場、リンゴ、住民、掲示板のイベント | WASDまたは矢印、クリック、接近時にE |

## 時の回廊｜エリア別バトル

広場から古墳群・戦場跡・洞窟を訪れる、架空のゲーム用の見本です。勝負の能力値と会話はゲーム内の設定です。

| エリア | 相手・イベント | 既定の設定 |
| --- | --- | --- |
| 広場 | 中大兄皇子 | HP 56。毎ターン攻撃します。 |
| 広場の近く | 犬養毅 | HP 30。最初にコマンドを選ぶと、第1ターンにHPが0になります。 |
| 古墳群 | 卑弥呼 | HP 42。威力5と7の行動を交互に使います。 |
| 古墳群 | 楯築墳丘墓 | HP 160。墳丘の姿で、攻撃の威力は低めです。 |
| 戦場跡 | 足利尊氏 | HP 93。最大威力18の一撃を含む、見本中で最も攻撃力が高い相手です。 |
| 洞窟 | 大塩平八郎 | 会話で洗心洞Prefabを洞窟内に配置し、「テストコメント」を表示。既定で1.5秒後に広場へ移動し、同じ文章が広場にも表示されます。 |

- 広場シーン `Assets/ToUnityWorkbench/Demo/Stages/plaza.unity` を開いて Play を押します。
- WASDまたは矢印で移動。人物か紫色の案内所の近くで **E** を押します。案内所で **1・2・3** を押して行き先を選びます。古墳群・戦場跡・洞窟の案内所から広場へ戻れます。どのエリアへも勝利を条件にせず移動できます。
- 勝負中は **1 攻撃／2 防御しながら攻撃／3 回復**。**Esc** で中断、探索中の **R** で全回復です。
- 洗心洞はPlay中の配置です。同じプレイで洞窟に再訪すると復元します。Unityのシーンへの保存や、Play終了後の引き継ぎは行いません。

### あとからエリア・敵・イベントを編集する

`examples/history.json` をコピーして編集し、Workbenchの **ステージ設定・公開前調査 → ステージJSONを選択** で開きます。出力が衝突する場合は、別の3Dプロジェクトに配置してください。

| 項目 | 変更内容 |
| --- | --- |
| `grid` / `history.theme` | 通路・壁・開始地点 `S`・案内所 `G`、エリアの色 |
| `history.exits` | 案内所に出す移動先IDを最大3件 |
| `encounters[].cell` | 敵の位置。左上を `[0, 0]` として `[列, 行]` |
| `encounters[].hp` / `moves` | 最大HPと、順番に繰り返す行動の威力・表示文 |
| `encounters[].zero_hp_turn` | 指定ターン開始時にHPを0にする設定。0または省略で通常戦 |
| `encounters[].appearance` | `person`（人物）または `mound`（墳丘） |
| `history.talk` | 会話相手の位置、文章、Prefab、配置場所、移動先、待ち時間 |
| `history.decorations` | 旗・小さな墳丘・岩・灯籠の種類と座標 |

`talk.prefab` は同梱の `senshindo`、または既存の `Assets/.../Example.prefab` を指定できます。同梱版の生成先は `Assets/ToUnityWorkbench/Demo/Prefabs/Senshindo.prefab` です。同時に置くオブジェクトの名前は `spawn_name` で変更できます。

```powershell
py -3 app.py --preview history_encounters --spec examples/history.json
```

## 暮らし＋生き物育成RPG『星つぎの庭』

生成する見本には3地区あります。住人、畑、野生の生き物、収集物と出口が生成され、各地区で出会った生き物を仲間にして進みます。

- **WASD / 矢印** で移動します。
- 茶色い畑の近くで **E** を押して種をまきます。オレンジの住人の近くで **R** を押して翌日に進め、畑で **E** を押すと実を収穫できます。
- 緑色の生き物の近くで **E** を押してコマンド戦を始めます。**1** は集中、**2** は防御、**3** は実を使う行動、**Backspace** は離脱です。勝つと仲間になり、仲間になった場所で **E** を押すと実を使ってチームを育成できます。
- 生き物を仲間にし、地区の収集物をそろえて紫色の出口へ進みます。ステージクリア後の **Enter** で次の地区へ進めます。仲間・実・育成段階は同じプレイ中に次の地区へ引き継ぎます。ゲーム終了後のセーブは未実装です。

見本の変更は `examples/village.json` を複製して行います。従来の配置記号に `V`（住人）、`P`（畑）、`M`（生き物）を追加し、各ステージの `creature` に名前を指定します。生き物の見た目はUnityの基本形状です。前バージョンの生成物があるプロジェクトで新しい内容を試す場合は、空の3Dプロジェクトを用意すると既存の配置データとの衝突を避けられます。

## RPGツクールMV / MZから配置を取り込む

RPGツクールをマップやイベントを置くためのエディタとして使えます。マップの位置関係をWorkbench用JSONに変換し、Unityのステージ生成に使います。

1. 自分のMV / MZプロジェクトの `data/Map001.json` などを指定します。変換上限は30マップ、各32×32マスです。
2. `examples/rpg-maker/tile-rules.json` を複製し、`tilesets` にタイルセットIDごとの対応表を作ります。1〜4番目の描画層で使うタイルIDを `.`（通路）か `#`（壁）に割り当てます。同じマスで壁指定が1つでもあれば壁になります。不明なIDは変換時のメッセージに出ます。見本のIDは動作確認用です。
3. ツクールのイベント名を以下の名前にして、マップ上に配置します。

| イベント名 | Unityの配置 |
| --- | --- |
| `TO_START` | プレイヤーの開始地点 |
| `TO_EXIT` | 出口 |
| `TO_ITEM` | 収集物 |
| `TO_CHECKPOINT` | 復帰地点 |
| `TO_HAZARD` | 踏むと復帰するマス |
| `TO_RESIDENT` | 住人 |
| `TO_GARDEN` | 畑 |
| `TO_CREATURE:Nibbud` | 名前付きの生き物 |

4. Workbenchで **暮らし＋生き物育成RPG → ステージ設定・公開前調査 → ツクールのマップを変換** を選びます。マップ、対応表、ゲーム名、保存先を指定すると、変換結果がそのまま生成プレビューに入ります。
5. **シーン・Prefabを自動生成**を押します。各マップを1シーンに変換し、選んだ順序で地区をつなぎます。アプリで複数ファイルを選ぶ場合はファイル名順です。

取り込むのは対応表で指定した床・壁と、上の名前を持つイベントの座標です。タイル画像、タイルセットの通行設定、イベントページの会話・コマンド、プラグイン、音楽はUnityへ移しません。ツクールのマップで使用するタイルと通行設定については [RPGツクールMZ公式ヘルプのマップ解説](https://rpgmakerofficial.com/product/MZ_help-en/01_07.html) を参照してください。

ツクールを起動せずに同梱のサンプルで変換を試すこともできます。

```powershell
py -3 app.py --import-rpg-map examples/rpg-maker/Map001.json --tile-rules examples/rpg-maker/tile-rules.json --output imported-stages.json
py -3 app.py --preview village_creatures --spec imported-stages.json
```

## 3Dステージを一括生成

同梱の見本は3ステージです。Unityの基本形状で作ったサンプルキャラ、床、当たり判定付きの壁、収集物、チェックポイント、復帰マス、出口を配置します。WASD・矢印で移動し、収集物をそろえて出口に入るとクリアです。Enterで次のステージへ進みます。生成先は `Assets/ToUnityWorkbench/Demo/` です。

1. `examples/stages.json` を複製し、名前と配置図を編集します。
2. Workbenchの **ステージ設定・公開前調査 → ステージJSONを選択** から読み込みます。
3. **シーン・Prefabを自動生成** を押します。Unityのシーン生成と既定のアセット名は配置図に基づきます。
4. Unityでプレイするには **Tools → To → Workbench → ステージを生成して開く** を選びます。Windows用の試作を出力する場合は **Windows試作ビルド** を選びます。使用するUnity EditorにWindows向けのビルドサポートが必要です。

| 記号 | 配置 |
| --- | --- |
| `.` | 通路 |
| `#` | 壁 |
| `S` | 開始地点。各ステージに1つ |
| `*` | 収集物。各ステージに1つ以上 |
| `C` | チェックポイント |
| `X` | 踏むと直前のチェックポイントに戻る |
| `G` | 出口。各ステージに1つ |

設定上限は1プロジェクト30ステージ、各マップ32×32です。収集物・チェックポイント・出口が開始地点から歩いて到達できるかを事前検証し、Unity側では1ステージを1シーンにして共通Prefabを参照します。これらの数値は入力の上限です。Unityの生成所要時間、ビルドサイズ、実行性能は未計測です。

すでに生成したプロジェクトに別の配置図を配置しようとすると衝突で停止します。比較したい別案は別プロジェクトに配置できます。既存プロジェクトを使う場合は、必要な変更を保存してから、Unity上で生成済みのフォルダーを退避して作り直してください。配置図の `title`、`title_reading`、`characters`、`mechanics` は調査メモに使われます。

## 公開前の調査メモ

1. ゲームタイトル、読み、キャラクター名、チェックしたいゲームの仕組みを配置図JSONに入力します。
2. **web_snapshotsを選択** でToの `backend/data/web_snapshots/` を指定します。添付ScrapingHandlerが保存する `snap_*.json` から、ページタイトル、取得元URL、取得日を照合に使います。
3. **公開前の調査メモを保存** で、重複候補と検索先をまとめたHTMLを作ります。スナップショットなしでも検索リンクを作成できます。外部の画像とテキストはUnityに取り込みません。

商標はJ-PlatPatで表記と称呼（読み）が近い候補を探し、指定商品・役務と権利状況を確認します。特許は仕組みをキーワードにして候補を探し、対象国、公報番号、権利状況、請求項と実装の対応を確認します。保存ページに候補が0件でも調査は未完了です。画像、モデル、音楽、フォントなどを差し替える場合は、個別に出典とライセンスを記録します。 [特許庁の商標検索案内](https://www.jpo.go.jp/support/startup/shohyo_search.html) · [特許法の解説](https://www.jpo.go.jp/news/shinchaku/event/seminer/text/document/2020_nyumon/1_2_1.pdf) · [文化庁の著作物利用案内](https://www.bunka.go.jp/seisaku/chosakuken/seidokaisetsu/chosakukensha_fumei/)

```powershell
py -3 app.py --preview stage_adventure --spec examples/stages.json
py -3 app.py --review review.html --spec examples/stages.json --snapshots "C:\To\backend\data\web_snapshots"
```

## 配置、再実行、ログ

- **生成ファイルを配置**から配置だけを行うこともできます。Unity Editorを開き、コンパイル後に **Tools → To → Workbench** 配下の対象テンプレートの生成メニュー を選ぶと同じサンプルを作成できます。
- **生成ファイルをZIPで保存**は、プレビューに表示するC#を `Assets/` から始まる構成で保存します。Unityに展開した後は同じメニューを使えます。
- 1プロジェクトにつき1テンプレートに対応します。配置済みのC#と内容が一致する場合は再利用し、変更済みのC#や別テンプレートと衝突する場合はアプリが配置を中止します。別ジャンルを試すときは別のプロジェクトを選択します。
- 生成済みのシーンは再利用します。Unityを途中で強制停止した場合は、Unityのログと `Assets/ToUnityWorkbench/Demo/` を確認し、必要なファイルを退避してから再生成します。再生成向けに空のプロジェクトを用意することもできます。
- 一括Prefab化ツールを含めた場合、Unityの **Tools → To → Workbench → Auto Prefab Generator** から選択したアセットをPrefabにできます。標準の出力先は `Assets/ToUnityWorkbench/Generated/` です。

## Toとの接続

アプリは、添付の `UnityTool` とテンプレート生成器を再利用しています。To本体と独立して起動でき、Toからは一覧・プレビューを呼び出せます。

```powershell
py -3 app.py --list
py -3 app.py --preview shooter_vertical --name Practice
```

`--preview` は生成・配置予定のファイル情報をJSONで返します。ToのPythonプロセスでC#本文を扱う場合は、同梱の [TO-INTEGRATION.md](TO-INTEGRATION.md) にある `UnityTool.preview_template()` を使用します。To本体の登録と、その環境での接続確認は未実施です。

## 検証範囲

従来テンプレートの回帰テスト、暮らしRPGと時の回廊の生成計画、エリアとイベントの入力検証、ファイル配置をPython側で確認しました。この環境ではUnity EditorでのC#コンパイル・Playモード・Windows試作ビルドと、Windowsの画面起動は未検証です。

Unity Editorのバッチ起動の仕様は [Unity公式マニュアル](https://docs.unity3d.com/ja/current/Manual/build-command-line.html) を参照してください。
