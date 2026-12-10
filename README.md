<img src="images/skysplat_logo1.png" width="300" alt="SkySplat Logo">

# SkySplat: 3DGS Blender Toolkit

SkySplat is a Blender addon for creating 3D Gaussian Splats from video and photos without leaving Blender. You wire up a node graph that goes from source footage through frame extraction, COLMAP reconstruction, alignment, camera animation, and Gaussian Splatting training with [Brush](https://github.com/ArthurBrussee/brush).

<img src="images/indycar_splat_cleaned.jpg" width="700" alt="Gaussian splat of a 1911 Indy car, built from two phone videos and nine photos">

*One splat from two phone videos (one landscape, one portrait) and nine DSLR photos, reconstructed together.*

**✨ New in Version 0.5.0: Node Editor and Multi-Video Reconstruction**

- **A node editor for the whole pipeline.** Each step is a node; connect them and run them in order.
- **Several videos in one model.** Merge frames from any number of videos into a single COLMAP reconstruction and a single splat. Each video gets its own camera model, so mixing landscape and portrait clips or different phones works.
- **Stills alongside video.** Add a folder of photos to the same reconstruction, with one camera model per photo if they come from mixed cameras or zooms.
- **Align in the viewport.** Preview the COLMAP point cloud, move, rotate, and scale it, and bake that transform into the model before training.
- **One animated camera per video**, keyframed from the COLMAP poses.
- **Live logs and a Stop button** for COLMAP and Brush runs.

The original sidebar (N-menu) workflow still works, but it is now legacy and will be deprecated. It is summarized [at the end of this page](#legacy-sidebar-n-menu-workflow).

<img src="images/node_graph_multi_video.png" width="900" alt="SkySplat node graph: two videos and a folder of stills merged into one COLMAP reconstruction and one splat">

## The Nodes

Add nodes with **Shift+A → SkySplat** in the SkySplat node editor.

<img src="images/node_add_menu.png" width="400" alt="SkySplat Add menu listing all node types">

| Node | What it does |
|---|---|
| **Video** | Points at a video file and loads it into Blender's sequencer. |
| **Frames Folder** | Points at an existing folder of images (photos or already-extracted frames). |
| **Frame Extract** | Extracts frames from a Video with start, end, and step. |
| **Per-Image Cameras** | Gives every image in a folder its own camera model, for stills from mixed cameras, zooms, or orientations. |
| **Merge Frames** | Combines several frame sources into one reconstruction, one camera model per source. |
| **COLMAP Reconstruct** | Runs COLMAP feature extraction, matching, mapping, and undistortion. |
| **Load COLMAP** | Uses an existing COLMAP sparse model on disk instead of running COLMAP. |
| **Transform COLMAP** | Bakes a move/rotate/scale into the model, set by an object in the viewport or by typed values. |
| **Export COLMAP** | Writes the model to a folder of your choice in the standard `sparse/0` layout. |
| **COLMAP Cameras** | Creates keyframed Blender cameras from the COLMAP poses, one per source. |
| **Brush Dataset** | Lays out the model and images the way Brush expects. |
| **Brush Train** | Trains the Gaussian splat with Brush. |
| **Splat Output** | Lists the exported `.ply` files with a copy-path button for each. |
| **Load Splat** | Imports a splat into the scene using Blender's native Gaussian splat support (Blender 5.3+). |

## Requirements

- **Blender 5.0 or newer** (also compatible with Blender 4.0+)
- COLMAP (for reconstruction features)
- [Brush App](https://github.com/ArthurBrussee/brush) binaries (bundled with releases)

## Installation

### 1. Download and Install SkySplat

1. Download the latest release zip file from [SkySplat Releases](https://github.com/kyjohnso/skysplat_blender/releases/latest)

   **OR**

   Download the latest development version via the GitHub Download ZIP link under the code button at [skysplat_blender](https://github.com/kyjohnso/skysplat_blender)

   <img src="images/download_zip.png" width="400" alt="Download ZIP">

2. Open Blender and navigate to Edit → Preferences → Add-ons
3. Click "Install..." and select the downloaded ZIP file
4. Enable the addon by checking the box next to "3D View: SkySplat: 3DGS Blender Toolkit"

### 2. Install COLMAP

[COLMAP](https://colmap.github.io/) is required for the Structure from Motion reconstruction features. Choose the installation method for your operating system:

#### macOS (Recommended: Homebrew)
```bash
brew install colmap
```
The executable will be installed to `/opt/homebrew/bin/colmap` (Apple Silicon) or `/usr/local/bin/colmap` (Intel).

#### Linux (Package Manager)
**Ubuntu/Debian:**
```bash
sudo apt update
sudo apt install colmap
```

**Fedora/RHEL:**
```bash
sudo dnf install colmap
```

**Arch Linux:**
```bash
sudo pacman -S colmap
```

The executable will typically be installed to `/usr/bin/colmap`.

#### Windows (Pre-compiled Binary)
1. Download the latest Windows release from [COLMAP GitHub Releases](https://github.com/colmap/colmap/releases)
2. Extract the ZIP file to a location like `C:\Program Files\COLMAP\`
3. The executable will be at `C:\Program Files\COLMAP\bin\colmap.exe`
4. Optionally, add the `bin` directory to your system PATH for easier access

**Note:** For SkySplat to work properly, you'll need to know the path to the COLMAP executable. The addon will attempt to auto-detect common installation paths, but you can manually specify the path on the COLMAP Reconstruct node if needed.

### 3. Fix Brush Binary Permissions

Brush binaries are bundled with the addon for all platforms. On macOS and Linux, you need to make them executable and may need to remove quarantine attributes.

#### macOS

```bash
# Navigate to the addon binaries directory
cd ~/Library/Application\ Support/Blender/5.0/scripts/addons/skysplat_blender/binaries/

# Make executable
chmod +x brush_app_mac

# Remove quarantine attribute (if you get "Apple could not verify" error)
xattr -d com.apple.quarantine brush_app_mac
```

#### Linux

```bash
# Navigate to the addon binaries directory
cd ~/.config/blender/5.0/scripts/addons/skysplat_blender/binaries/

# Make executable
chmod +x brush_app_linux
```

#### Windows

No additional steps required - the `.exe` file should work directly.

#### Alternative: Build from Source

For the most up-to-date version or if you want to modify the source code:

1. **Install Rust** (if not already installed):
   ```bash
   curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh
   source ~/.cargo/env
   ```

2. **Clone and build Brush**:
   ```bash
   git clone https://github.com/ArthurBrussee/brush.git
   cd brush
   cargo build --release
   ```

3. **Locate the executable**:
   - **Windows**: `target/release/brush_app.exe`
   - **macOS/Linux**: `target/release/brush_app`

**Important**: You will need to know the full path to the compiled executable (e.g., `/home/username/brush/target/release/brush_app`) as you'll need to specify this path in the Brush Train node's "Brush" field.

**Note**: The SkySplat addon will automatically attempt to detect the bundled binaries first, then fall back to common build locations like `~/projects/brush/target/release/brush_app`. If none are found, you can manually specify the path on the Brush Train node.

---

## Node Workflow Walkthrough

This walkthrough builds the splat shown above. You can follow along with the same data: [1911_indycar_example.zip](https://skysplat.net/1911_indycar_example.zip) (350 MB) contains the two videos and a `single_frames` folder with nine photos.

Save your `.blend` first. Each node keeps its output in its own folder under `skysplat_workspace/` next to the `.blend` (or in your home folder if the file is unsaved).

### 1. Open the SkySplat node editor
- Change any editor area's **Editor Type** to **SkySplat**
- Click **New** to create a node tree
- Press **Shift+A → SkySplat** to add nodes. Dragging a link out of a socket into empty space also opens a search of compatible nodes

### 2. Add your sources
- **Video**: one node per video. Set the file path and click **Run** to load it into the sequencer
- **Frames Folder**: for photos, point it at the folder and click **Run**

### 3. Extract frames
- Connect each Video to a **Frame Extract** node
- Running the Video node fills in the frame range and picks a step that gives roughly 150 frames; adjust if you want more or fewer
- Click **Run** on each Frame Extract

### 4. Combine the sources
- Add a **Merge Frames** node and connect every Frame Extract to it. A new input appears as you connect each one
- For photos from mixed cameras, zooms, or orientations, put a **Per-Image Cameras** node between the Frames Folder and Merge Frames. Photos that all share one camera and zoom can connect directly
- Click **Run**. The node reports how many sources are connected

A single video does not need Merge Frames: connect Frame Extract straight to COLMAP Reconstruct.

### 5. Run COLMAP
- Connect Merge Frames to **COLMAP Reconstruct**
- Choose the camera model and matching type. Use **Exhaustive** matching for multi-video runs so frames from different videos are matched against each other
- Choose the mapper. **Incremental** is COLMAP's classic mapper. **Global (GLOMAP)** is COLMAP's global mapper, which is often much faster on large image sets; it needs COLMAP 4.0 or newer, and the node tells you if your COLMAP is too old
- Click **Run**. COLMAP runs in the background and Blender stays responsive
- The **log button** next to Run opens a live log in a text editor window, the **folder button** opens the node's output folder, and a **Stop** button appears while the node is running

<img src="images/node_colmap_log.jpg" width="600" alt="Live COLMAP log in Blender's text editor">

Matching time grows quickly with the number of images, since every image is compared with every other one. Around 150 frames per video is a good starting point.

### 6. Align the model
- Connect COLMAP Reconstruct to **Transform COLMAP**
- Click **Show in Viewport**. The COLMAP point cloud appears under an empty, and that empty becomes the node's transform object
- Move, rotate, and scale the empty until the scene sits where you want it. Keep the scale uniform (the same on X, Y, and Z)
- Click **Run** to bake the transform into the model. Everything downstream uses the aligned model

<img src="images/node_transform_object.png" width="320" alt="Transform COLMAP node using a viewport object"> <img src="images/node_transform_fields.png" width="320" alt="Transform COLMAP node with typed location, rotation, and scale">

*Left: transform taken from the preview empty. Right: with no object set, type the location, rotation, and scale directly.*

### 7. Create animated cameras
- Connect Transform COLMAP to **COLMAP Cameras** and click **Run**
- You get one keyframed camera per video (and one per photo when Per-Image Cameras is used), named `SkySplatCam_<source>`
- **Set Scene Range/Resolution** sets the scene's frame range and render resolution from the first camera

<img src="images/node_camera_motion_paths.jpg" width="800" alt="Camera paths of both videos around the reconstructed car">

*Both video cameras' paths around the car, shown with Blender's motion paths, plus the still-photo cameras.*

<img src="images/node_colmap_cameras.jpg" width="700" alt="Still-photo cameras positioned around the reconstruction">

Blender uses one render resolution for the whole scene, so when sources have different shapes (landscape and portrait, for example) every camera is drawn with the first camera's frame shape. The camera positions and orientations are still correct.

### 8. Train the splat
- Connect Transform COLMAP to **Brush Dataset** and click **Run**
- Connect Brush Dataset to **Brush Train**, set the total steps and maximum resolution, and click **Run**
- Turn on **With Viewer** to watch training in the Brush window

<img src="images/brush_viewer_indycar.jpg" width="700" alt="Brush viewer during training, comparing the splat with a source photo">

Brush only prints its progress to a terminal, so the Brush Train log is currently empty. Use the viewer to follow training.

### 9. Load and clean up the splat
- **Blender 5.3+**: connect Brush Train to **Load Splat** and click Run. It imports the latest iteration as a native Gaussian splat. After a run it lists every iteration; choose one and Run again to swap it in. The new splat replaces the old one and keeps its position and collection. Edits you made to the old splat, such as deleted floaters, are lost
- **Older Blender**: connect Brush Train to **Splat Output**. It lists the exported `.ply` files, each with a button that copies its path. Import the `.ply` with a splat addon such as [KIRI Innovation's 3DGS Render Addon](https://github.com/Kiri-Innovation/3dgs-render-blender-addon)
- Because the model was aligned before training, the splat is in the same coordinates as the aligned point cloud and the COLMAP Cameras
- A raw splat usually includes the surroundings and stray "floaters". In Edit Mode, select the points you don't want and delete them

<img src="images/indycar_splat_raw.jpg" width="700" alt="Raw splat including the surrounding museum and floaters">

*The raw splat: the whole room came along.*

<img src="images/indycar_splat_cleanup_selection.jpg" width="700" alt="Top view with everything outside the car's platform selected for deletion">

*From the top view, everything outside the platform is selected and deleted.*

<img src="images/indycar_splat_cleaned_side.jpg" width="700" alt="Cleaned splat from the side">

### Tips
- **Status**: each node shows Clean (never run), Dirty (an input or setting changed since the last run), Running, Done, or an error. Re-run a Dirty node, then the nodes after it
- **Run order**: Run acts on one node at a time, so run the graph from left to right
- **Reusing a reconstruction**: a **Load COLMAP** node can stand in for COLMAP Reconstruct when you already have a sparse model on disk
- **Taking the model elsewhere**: **Export COLMAP** writes the aligned model to any folder

---

## Running Blender from the Command Line

Starting Blender from a terminal shows Python errors and addon logging that the Blender window hides, which helps when something goes wrong.

**macOS:**
```bash
/Applications/Blender.app/Contents/MacOS/Blender
```

**Linux:**
```bash
blender
```

**Windows:**
```cmd
"C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
```

## Contributing

The best thing someone can do is try this workflow with their own drone videos and please tell me about your experience. This is still and early project and I know with an engaged open source community we can create some amazing splats, renders, experiences and art.

<img src="images/school5.png" width="600" alt="School Scene">

This development has been tested on macOS (Apple Silicon) with Blender 5.0, but the code is designed to be platform-agnostic. I would love if people wanted to try this out on Windows or Linux and could provide feedback or contribute to the project.

If you have any ideas for further features, bug reports, or want to help work on documentation, please feel free to fork the code and send a pull request or reach out.

## License

SkySplat_blender is licensed under the MIT License. A single file was forked from [COLMAP](https://colmap.github.io/) (utils/read_write_model.py) and it retains the original copyright.

Brush is built separately and no code is included in SkySplat. Also, it is licensed under Apache v2, and this license should be adhered to.

None of the code from [Gaussian Splatting](https://github.com/graphdeco-inria/gaussian-splatting) is included in this repo, however, if you use it all of its copyright and license conditions should be adhered to.

## Version History

**Version 0.5.3** (Current)
- ✅ **Load Splat** node imports a trained splat as a native Gaussian splat on Blender 5.3+ (#68)
- ✅ Fixed the first node in a new SkySplat tree appearing tiny and far from the cursor

**Version 0.5.1**
- ✅ Fixed Brush training aborting before the first step when Blender is started from its Start menu or desktop shortcut on Windows (#65)

**Version 0.5.0**
- ✅ **Node editor** for the full pipeline, with background runs, live logs, and a Stop button
- ✅ **Multiple videos in one COLMAP model and splat**, each with its own camera model
- ✅ **Stills with video**, including one camera model per photo
- ✅ **Transform COLMAP** with a viewport preview, **Load COLMAP**, and **Export COLMAP** nodes
- ✅ **One animated camera per source**
- ✅ Sidebar workflow marked as legacy

**Version 0.4.2**
- ✅ Image sequence support in the sidebar
- ✅ Fix for "Qt platform plugin not found" when running COLMAP on Windows

**Version 0.4.0**
- ✅ **Multi-instance support** for Video, COLMAP, and Brush panels
- ✅ **Animated camera creation** from COLMAP cameras with smooth quaternion interpolation
- ✅ **Blender 5.0 compatibility** (also works with Blender 4.0+)

**Version 0.3.0**
- ✅ Packaged Brush app binaries with the addon
- ✅ Automatic frame step calculation for optimal frame extraction

## Future Work

1. Combining separately reconstructed COLMAP models
2. Capturing Brush training progress in the node log
3. Per-camera frame shape for mixed landscape and portrait sources
4. Integration of SRT metadata for improved COLMAP initialization

<img src="images/pumproom_brush_50000.png" width="600" alt="Pumproom Brush Training Result">

## Acknowledgments

Without these open source (or source available in one case) projects, I would have nothing in this project. If you find this workflow useful, please consider giving these projects a star or following them on GitHub to stay updated with their development.

- [Blender](https://www.blender.org/)
- [COLMAP](https://colmap.github.io/)
- [Brush App](https://github.com/ArthurBrussee/brush) - Current preferred implementation for 3dgs
- [Gaussian Splatting](https://github.com/graphdeco-inria/gaussian-splatting) - Original source for performing Gaussian Splatting
- [RedShot AI Tutorial](https://www.reshot.ai/3d-gaussian-splatting) - I used this tutorial extensively as I was working my way through my first gaussian splats
- [KIRI Innovation's 3DGS Render Addon](https://github.com/Kiri-Innovation/3dgs-render-blender-addon)

Happy Splatting!🎨

Kyjohnso

<img src="images/lighthouse_rendered1.png" width="600" alt="Lighthouse Render">

---

## Legacy: Sidebar (N-menu) Workflow

The original panel-based workflow is still included but will be deprecated in a future release. New projects should use the node editor above. The sidebar handles one video per reconstruction; it cannot merge several videos into one model.

Open the sidebar in the 3D View (press N) and select the **SkySplat** tab.

1. **Media Loader panel**: click **+** to add a media instance, choose a video file or the first frame of an image sequence, and click **Load Video/Images**. Set the frame range and step, then click **Process Frames**.
2. **COLMAP panel**: an instance is created for each loaded video with its paths filled in. Choose the camera model and matching type and click **Run COLMAP**.
3. **Transform**: click **Load COLMAP Model**, move, rotate, and scale the `COLMAP_Root` object, then click **Export Transformed Model**.
4. **Camera animation** (optional): click **Create Camera Animation** to get a keyframed camera that follows the COLMAP poses.
5. **Gaussian Splatting (Brush) panel**: click **Prepare Brush Dataset**, add a splat instance, set the training parameters, and click **Run Brush Training**.
6. Import the resulting `.ply` with a splat addon.

Each panel supports multiple independent instances, so several videos can be processed side by side in one `.blend` without file collisions. An example drone video for this workflow is available at [windsor_silo](https://skysplat.net/DJI_20250731122012_0009_D_windsor_silo_new_small.mp4).

<img src="images/colmap_panel_settings_and_processing.png" width="400" alt="Legacy COLMAP sidebar panel">

<img src="images/animated_camera_perspective.gif" width="500" alt="Animated camera from COLMAP">

More detail on the multi-instance panels is in [docs/MULTI_INSTANCE_WORKFLOW.md](docs/MULTI_INSTANCE_WORKFLOW.md).

---

### Legacy - Install GraphDeco-INRIA's [gaussian-splatting](https://github.com/graphdeco-inria/gaussian-splatting) python package

The original SkySplat addon used the GraphDeco-INRIA's gaussian-splatting software. These install instructions are provided for completeness.

   1. clone the repository
   ```
   git clone git@github.com:graphdeco-inria/gaussian-splatting.git --recursive
   cd gaussian-splatting
   ```
   2. Virtual Environment - I highly recommend installing the gaussian-splatting software in a virtual environment to avoid conflicts with other python packages you may have installed. Here is how you would create and activate a virtual environment in bash:
   ```
   python3 -m venv venv
   source venv/bin/activate
   ```
### 3. Install the python dependencies
   ```
   pip install plyfile tqdm
   ````
   The submodules in the gaussian splatting repository depend on torch. You can install torch a variety of ways, but I find it most continent to install it via pip, just like the other dependencies. We will give pip a index url that is for your specific CUDA version (in this example I am installing 12.6). You can find your specific CUDA version by running;
   ```
   nvcc --version
   ```
   Then install torch via pip;
   ```
   pip install torch --index-url https://download.pytorch.org/whl/cu126
   ```

   At this point, I find it useful to verify that the installed torch version is compatible with your CUDA version and GPU. You can run the following commands in a python interpreter or put them in a file and run it.

   ```
   #!/usr/bin/env python3.11
   verify_cuda_torch.py

   import torch

   if torch.cuda.is_available():
      print("CUDA is available! You have", torch.cuda.device_count(), "GPU(s).")
      print("Device name:", torch.cuda.get_device_name(0))
   else:
      print("CUDA is not available. Check your installation.")
   ```

   Note: I have occasionally had problems with creating a venv, activating it, and then the python command pointing to a different version of python. Depending on your version of python and how you setup your environment, you may need to adjust how you call this file that you just created. For instance, I called the above file with the command:
   ```
   python3.11 verify_cuda_torch.py
   ```
   If you encounter issues, try creating a new venv and reinstalling torch there.

   Now you should be able to install the gaussian-splatting dependencies:
   ```
   pip install submodules/diff-gaussian-rasterization
   pip install submodules/simple-knn
   ```
   Make note of where you cloned the code to and where the virtual environment directory is located, these will be needed in blender to call the gaussian-splatting software
