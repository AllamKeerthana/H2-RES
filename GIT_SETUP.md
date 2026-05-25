# 🚀 GitHub Setup Guide for H2-RES Project

## Clean GitHub Push Instructions

Follow these steps to create a clean repository on GitHub and push your project.

---

## Step 1: Create a New Repository on GitHub

1. Go to [GitHub.com](https://github.com)
2. Click **New Repository** (or use [github.com/new](https://github.com/new))
3. **Repository name**: `H2-RES` (or your preferred name)
4. **Description**: "Hydrogen Renewable Energy Storage with RL optimization"
5. **Visibility**: Choose **Public** (recommended for portfolio) or **Private**
6. **DO NOT initialize with README, .gitignore, or license** ← Important! We have ours already
7. Click **Create Repository**

You'll see a page with setup instructions. Copy your repository URL:
```
https://github.com/AllamKeerthana/H2-RES.git
```

---

## Step 2: Initialize Git in Your Local Project

Open PowerShell or Command Prompt in your project folder:

```powershell
cd "c:\Users\keert\Downloads\set 2\set"
```

Initialize Git:
```powershell
git init
```

Configure Git (one-time setup):
```powershell
git config --global user.name "Your Name"
git config --global user.email "your.email@gmail.com"
```

---

## Step 3: Add All Files to Git

Stage all files (the `.gitignore` will automatically exclude cache files):
```powershell
git add .
```

Verify what will be committed:
```powershell
git status
```

You should see:
- ✅ `.gitignore`
- ✅ `README.md`
- ✅ All `.m` files (MATLAB scripts)
- ✅ All `.slx` files (Simulink models)
- ✅ `/data/h2_res_data.csv`
- ✅ `/python-files/` scripts
- ✅ `/plots/` (PNG images)
- ✅ `.mat` trained agents
- ❌ NO `slprj/`, `.slxc`, `__MACOSX`, `.DS_Store` (excluded by .gitignore)

---

## Step 4: Create Your First Commit

```powershell
git commit -m "Initial commit: H2-RES - Hydrogen Energy Storage with RL Optimization"
```

Or with more details:
```powershell
git commit -m "feat: Initial project commit

- Add Simulink models (baseline + DQN/DDPG RL environments)
- Add trained RL agents (DQN and DDPG)
- Add NASA POWER meteorological dataset
- Add MATLAB training scripts
- Add Python data visualization utilities
- Add comprehensive documentation"
```

---

## Step 5: Add Remote Repository & Push

Replace `YOUR_USERNAME` and `REPO_NAME` with your actual GitHub info:

```powershell
git remote add origin https://github.com/YOUR_USERNAME/H2-RES.git
```

Verify remote was added:
```powershell
git remote -v
```

Push to GitHub:
```powershell
git branch -M main
git push -u origin main
```

You'll be prompted to authenticate:
- **Username**: Your GitHub username
- **Password**: Use a **Personal Access Token** (not your actual password)
  - [Create Token](https://github.com/settings/tokens/new) → Select `repo` scope → Copy & paste

---

## Step 6: Verify Your GitHub Repository

1. Go to `https://github.com/AllamKeerthana/H2-RES`
2. Verify you see:
   - ✅ All folders: `models/`, `data/`, `python-files/`, `plots/`
   - ✅ All `.m` files, `.slx` files, trained agents
   - ✅ Beautiful README with project overview
   - ✅ Professional `.gitignore`
   - ❌ NO cache files, no Mac junk, no `.slxc` files

---

## 📋 Quick Reference: All Commands

```powershell
# Navigate to project
cd "c:\Users\keert\Downloads\set 2\set"

# Initialize Git
git init

# Configure Git (first time only)
git config --global user.name "Your Name"
git config --global user.email "your.email@gmail.com"

# Stage all files
git add .

# Check status
git status

# Create first commit
git commit -m "Initial commit: H2-RES project"

# Add remote
git remote add origin https://github.com/AllamKeerthana/H2-RES.git

# Push to GitHub
git branch -M main
git push -u origin main
```

---

## ⚠️ Troubleshooting

### **Issue: "remote origin already exists"**
```powershell
git remote remove origin
git remote add origin https://github.com/YOUR_USERNAME/H2-RES.git
```

### **Issue: "Permission denied (publickey)"**
You need SSH keys. Easier solution: Use HTTPS with Personal Access Token

### **Issue: Large files rejected (>100MB)**
The `.mat` files might be large. Check with:
```powershell
git ls-files --size
```
If > 100MB, consider using [Git LFS](https://git-lfs.github.com/) or splitting the file.

### **Issue: ".gitignore not working"**
Remove cached files first:
```powershell
git rm --cached slprj/ -r
git rm --cached *.slxc
git commit -m "Remove cache files from tracking"
```

---

## 🎉 Success!

Your clean, professional H2-RES repository is now on GitHub! 

### Next Steps (Optional):
1. **Add Topics** to GitHub repo (Settings → Topics)
   - `reinforcement-learning`
   - `matlab-simulink`
   - `renewable-energy`
   - `hydrogen-storage`
   - `energy-systems`

2. **Enable GitHub Pages** (Settings → Pages) to create a project website

3. **Add a License** (if open-source):
   - Recommend: MIT, Apache 2.0, or GPL-3.0

4. **Create Releases** when you have major milestones:
   ```powershell
   git tag -a v1.0 -m "First release with trained agents"
   git push origin v1.0
   ```

---

## 📝 Future Commits

After initial setup, regular commits:

```powershell
# Make changes to your files
# Then:
git add .
git commit -m "describe your changes"
git push origin main
```

Good commit messages follow the pattern:
```
<type>: <subject>

<body (optional)>
```

Examples:
- `feat: Add DDPG agent training script`
- `fix: Correct wind turbine power calculation`
- `docs: Update README with usage examples`
- `refactor: Reorganize Simulink model structure`

---

Happy pushing! 🚀
