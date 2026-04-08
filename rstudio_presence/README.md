# RStudio Discord Rich Presence

Shows your RStudio activity on Discord with:
- **"Editing filename.R"** or **"Idling"**
- **Project name**
- **Elapsed time**
- **RStudio icon**

## Setup (one-time)

### 1. Create a Discord Application

1. Go to **https://discord.com/developers/applications**
2. Click **New Application** → name it **RStudio** (this name shows as the activity title in Discord)
3. Copy the **Application ID** from the General Information page
4. Go to **Rich Presence → Art Assets**
5. Click **Add Image(s)** and upload an RStudio logo (name the asset **`rstudio`**)
   - You can grab the official logo from: https://posit.co/wp-content/uploads/2022/10/rstudio-logo-flat.svg
   - Convert to PNG (at least 512×512) before uploading

### 2. Configure

Open `rstudio_presence/main.py` and replace:

```python
CLIENT_ID = "PASTE_YOUR_APPLICATION_ID_HERE"
```

with your Application ID from step 1, e.g.:

```python
CLIENT_ID = "1234567890123456789"
```

### 3. Install dependencies

```
pip install -r rstudio_presence/requirements.txt
```

### 4. Run

```
python -m rstudio_presence
```

Leave it running in the background while you use RStudio. It polls every 15 seconds.

## How it works

1. Checks if `rstudio.exe` is running via process list
2. Reads the RStudio **window title** to get the current file and project name
   - RStudio titles look like: `script.R - MyProject - RStudio`
3. Sends that info to Discord via local IPC (pypresence)

## What it looks like on Discord

```
Playing RStudio
  Editing analysis.R
  Project: MyProject
  01:23:45 elapsed
  [RStudio logo]
```

## Stop

Press `Ctrl+C` in the terminal, or just close it.
