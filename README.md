# INUNU One Editor sharing notes

このフォルダを別PCへ渡す場合は、以下のファイルを一緒に共有してください。

- `DPE_Tool/DPE_Tool_UI.py`
- `DPE_Tool/DPE_Tool_UI.hta`
- `DPE_Tool/build_exe.bat`
- `DPE_Tool/_tools/`
- DPE本体の `include`, `src`, `strings`, `graphics`, `scripts`, `deps`, `assembly`, `audio` など

## 起動

通常は `INUNU One Editor.exe` を起動します。起動後に編集対象のDPEフォルダを指定してください。未ビルド環境では `DPE_Tool_UI.py` または `DPE_Tool_UI.hta` を使用できます。

## Pythonの検出順

`_tools/DPE_UI_Run.bat` は次の順に `python.exe` を探します。

1. 環境変数 `DPE_PYTHON`
2. DPE_Toolフォルダ直下の `python37/python.exe`
3. DPE_Toolフォルダ直下の `.python37/python.exe`
4. よくあるインストール先
5. `PATH` 上の `python`

DPE本体のビルドは Python 3.7.x 推奨です。違うバージョンが見つかった場合は警告を出します。

## Pythonパッケージ

データリストのExcelインポート/エクスポートでは `openpyxl` を使用します。Python環境がPCごとに異なっても動くように、`build_exe.bat` は `_tools/_vendor/` へ必要パッケージを配置します。

別PCへ共有する場合は `_tools/_vendor/` も一緒に渡してください。手動で入れる場合は、ランチャーが使用するPythonで以下を実行します。

```bat
"C:\Path\To\python.exe" -m pip install --upgrade --target "_tools\_vendor" -r "_tools\requirements.txt"
```

## 推奨配置

チーム内で同じ手順にしたい場合は、`DPE_Tool` フォルダ直下にポータブルPythonを置く方法が一番安定します。

```text
NeoDark-DPE-main/
  DPE_Tool/
    python37/
      python.exe
    DPE_Tool_UI.hta
    DPE_UI_Run.bat
```

または、各PCで `DPE_PYTHON` に Python 3.7 の `python.exe` を指定してください。

```bat
setx DPE_PYTHON "C:\Path\To\Python37\python.exe"
```

## devkitPro

ビルドには `arm-none-eabi-gcc.exe` が必要です。`C:\devkitPro\devkitARM\bin` などが `PATH` に入っている必要があります。

`環境確認` ボタンで Python と `arm-none-eabi-gcc` が見えているか確認できます。

