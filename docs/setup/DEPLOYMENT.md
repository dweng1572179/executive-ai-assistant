# Deployment Guide

Complete guide to setting up, building, and distributing the Executive AI Assistant HUD.

---

## 📋 Quick Start

### Prerequisites

- **Node.js 18+** ([Download](https://nodejs.org/))
- **npm** (included with Node.js)
- **Google OAuth Credentials** (See [API_SETUP.md](API_SETUP.md))

### Setup Script (Recommended)

**macOS/Linux:**
```bash
./setup.sh
```

**Windows:**
```cmd
setup.bat
```

The setup script will:
1. Check for Node.js installation
2. Install dependencies
3. Prompt for OAuth credentials
4. Create `.env` file
5. Build the application
6. Optionally start the app

### Manual Setup

If you prefer to set up manually:

```bash
# Navigate to electron-hud directory
cd electron-hud

# Install dependencies
npm install

# Create .env file (see template below)
cp .env.example .env

# Build the application
npm run build

# Start the application
npm start
```

---

## 🔑 Environment Configuration

Create a `.env` file in the `electron-hud/` directory:

```env
# Google OAuth (Required for Gmail and Calendar)
GOOGLE_CLIENT_ID=your_client_id_here.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=your_client_secret_here

# HubSpot (Optional)
HUBSPOT_API_KEY=your_api_key_here
HUBSPOT_PORTAL_ID=your_portal_id_here

# Salesforce (Optional)
SALESFORCE_INSTANCE_URL=https://your-instance.salesforce.com
SALESFORCE_ACCESS_TOKEN=your_access_token_here
SALESFORCE_CLIENT_ID=your_consumer_key_here
SALESFORCE_CLIENT_SECRET=your_consumer_secret_here

# Application Settings
NODE_ENV=production
```

**Note**: Microsoft OAuth is optional and not required for core functionality.

For detailed instructions on obtaining API credentials, see [API_SETUP.md](API_SETUP.md).

---

## 🚀 Running the Application

### Development Mode

```bash
cd electron-hud
npm run dev
```

This starts:
- Vite dev server on `http://localhost:5173`
- Electron app with hot reload

### Production Mode

```bash
cd electron-hud
npm start
```

This:
1. Builds the renderer (React app)
2. Compiles TypeScript for main process
3. Starts Electron in production mode

---

## 📦 Building Distributable Packages

### Install Dependencies

First time only:
```bash
cd electron-hud
npm install
```

This will install `electron-builder` (version 25.1.8) which handles packaging.

### Platform-Specific Builds

**macOS:**
```bash
npm run build:mac
```

Creates:
- `dist-electron/Executive AI Assistant-{version}.dmg` - Installer
- `dist-electron/Executive AI Assistant-{version}-mac.zip` - Portable app

**Windows:**
```bash
npm run build:win
```

Creates:
- `dist-electron/Executive AI Assistant Setup {version}.exe` - Installer
- `dist-electron/Executive AI Assistant {version}.exe` - Portable executable

**Linux:**
```bash
npm run build:linux
```

Creates:
- `dist-electron/Executive AI Assistant-{version}.AppImage` - Universal Linux app
- `dist-electron/executive-ai-assistant-hud_{version}_amd64.deb` - Debian package

### Build for All Platforms

```bash
npm run build:all
```

**Note**: Cross-platform builds may require additional setup. macOS apps can only be built on macOS. Windows apps can be built on Windows or macOS with Wine.

### Build Configuration

Build settings are in `electron-builder.json`:

```json
{
  "appId": "com.executiveai.assistant",
  "productName": "Executive AI Assistant",
  "mac": {
    "category": "public.app-category.productivity",
    "target": ["dmg", "zip"]
  },
  "win": {
    "target": ["nsis", "portable"]
  },
  "linux": {
    "target": ["AppImage", "deb"],
    "category": "Office;Productivity"
  }
}
```

---

## 🎨 Application Icons

### Required Icon Files

Place icons in `electron-hud/build/`:

- **macOS**: `icon.icns` (1024x1024)
- **Windows**: `icon.ico` (256x256)
- **Linux**: `icons/` folder with PNG files (16x16, 32x32, 48x48, 64x64, 128x128, 256x256, 512x512, 1024x1024)

### Creating Icons

1. Create a 1024x1024 PNG source image
2. Convert to platform-specific formats:

**macOS (.icns):**
```bash
# Using ImageMagick and iconutil
mkdir icon.iconset
sips -z 16 16     icon.png --out icon.iconset/icon_16x16.png
sips -z 32 32     icon.png --out icon.iconset/icon_16x16@2x.png
sips -z 32 32     icon.png --out icon.iconset/icon_32x32.png
sips -z 64 64     icon.png --out icon.iconset/icon_32x32@2x.png
sips -z 128 128   icon.png --out icon.iconset/icon_128x128.png
sips -z 256 256   icon.png --out icon.iconset/icon_128x128@2x.png
sips -z 256 256   icon.png --out icon.iconset/icon_256x256.png
sips -z 512 512   icon.png --out icon.iconset/icon_256x256@2x.png
sips -z 512 512   icon.png --out icon.iconset/icon_512x512.png
sips -z 1024 1024 icon.png --out icon.iconset/icon_512x512@2x.png
iconutil -c icns icon.iconset
mv icon.icns build/
```

**Windows (.ico):**
Use [ImageMagick](https://imagemagick.org/):
```bash
convert icon.png -define icon:auto-resize=256,128,64,48,32,16 build/icon.ico
```

**Linux (PNG folder):**
```bash
mkdir -p build/icons
for size in 16 32 48 64 128 256 512 1024; do
  sips -z $size $size icon.png --out build/icons/${size}x${size}.png
done
```

---

## 🔐 Code Signing (Optional)

### macOS Code Signing

1. Join the [Apple Developer Program](https://developer.apple.com/programs/)
2. Create a Developer ID Application certificate
3. Set environment variables:

```bash
export CSC_LINK=/path/to/certificate.p12
export CSC_KEY_PASSWORD=your_certificate_password
```

4. Build with signing:
```bash
npm run build:mac
```

### Windows Code Signing

1. Obtain a code signing certificate
2. Set environment variables:

```bash
export WIN_CSC_LINK=/path/to/certificate.pfx
export WIN_CSC_KEY_PASSWORD=your_certificate_password
```

3. Build with signing:
```bash
npm run build:win
```

---

## 📤 Distribution

### Distributing to Users

1. **Build the package** for the target platform
2. **Upload to hosting**:
   - GitHub Releases (recommended for open source)
   - AWS S3 + CloudFront (for private distribution)
   - Your own web server
3. **Provide download links** to users

### Distribution Checklist

- [ ] Build for all target platforms
- [ ] Test installation on clean machines
- [ ] Verify OAuth credentials are NOT included in builds
- [ ] Include setup instructions with download
- [ ] Provide API setup guide (API_SETUP.md)
- [ ] Test feature flags are working
- [ ] Verify auto-update mechanism (if configured)

### Example Distribution README

Include this with your downloads:

```markdown
# Executive AI Assistant - Installation

## Download

Choose your platform:
- macOS: Executive-AI-Assistant-1.0.0.dmg
- Windows: Executive-AI-Assistant-Setup-1.0.0.exe
- Linux: Executive-AI-Assistant-1.0.0.AppImage

## Installation

### macOS
1. Open the .dmg file
2. Drag "Executive AI Assistant" to Applications
3. Open from Applications folder

### Windows
1. Run the installer .exe
2. Follow installation wizard
3. Launch from Start Menu

### Linux
1. Make the AppImage executable: `chmod +x Executive-AI-Assistant-1.0.0.AppImage`
2. Run: `./Executive-AI-Assistant-1.0.0.AppImage`

## Setup

1. Launch the application
2. You'll be prompted to connect Gmail/Calendar
3. Follow OAuth flow to grant permissions
4. Configure feature flags in Settings

For detailed setup instructions, see API_SETUP.md
```

---

## 🔧 Troubleshooting

### Build Errors

**"electron-builder not found"**
```bash
npm install electron-builder --save-dev
```

**"Cannot find module 'electron'"**
```bash
npm install
```

**macOS signing errors**
- Ensure you have a valid Developer ID certificate
- Run: `security find-identity -v -p codesigning`

### Runtime Errors

**"Missing credentials"**
- Check `.env` file exists in `electron-hud/`
- Verify `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` are set

**"OAuth flow failed"**
- Verify redirect URI is `http://localhost:5173/oauth/callback`
- Check OAuth consent screen settings in Google Cloud Console

**"Cannot connect to Gmail/Calendar"**
- Verify API scopes are enabled
- Check API quotas in Google Cloud Console

---

## 📊 Build Size Optimization

### Reducing Bundle Size

1. **Remove unused dependencies**:
```bash
npm prune --production
```

2. **Optimize Vite build**:
Edit `vite.config.ts`:
```typescript
export default defineConfig({
  build: {
    minify: 'terser',
    terserOptions: {
      compress: {
        drop_console: true,
      },
    },
  },
});
```

3. **Exclude dev dependencies from build**:
Electron Builder automatically excludes devDependencies.

### Expected Build Sizes

- **macOS .dmg**: ~150-200 MB (includes Electron runtime)
- **Windows .exe**: ~120-180 MB
- **Linux .AppImage**: ~140-190 MB

---

## 🚢 Continuous Deployment

### GitHub Actions Example

Create `.github/workflows/build.yml`:

```yaml
name: Build and Release

on:
  push:
    tags:
      - 'v*'

jobs:
  build:
    runs-on: ${{ matrix.os }}
    strategy:
      matrix:
        os: [macos-latest, windows-latest, ubuntu-latest]

    steps:
      - uses: actions/checkout@v3

      - name: Setup Node.js
        uses: actions/setup-node@v3
        with:
          node-version: 18

      - name: Install dependencies
        run: |
          cd electron-hud
          npm install

      - name: Build
        run: |
          cd electron-hud
          npm run dist

      - name: Upload artifacts
        uses: actions/upload-artifact@v3
        with:
          name: ${{ matrix.os }}-build
          path: electron-hud/dist-electron/*
```

---

## 🔄 Auto-Updates (Future Enhancement)

To enable auto-updates:

1. Set up a release server (GitHub Releases, S3, etc.)
2. Configure electron-builder publish settings
3. Implement update checks in app

Example `electron-builder.json` addition:
```json
{
  "publish": {
    "provider": "github",
    "owner": "your-username",
    "repo": "executive-ai-assistant"
  }
}
```

---

## 📚 Additional Resources

- [Electron Builder Documentation](https://www.electron.build/)
- [Electron Documentation](https://www.electronjs.org/docs)
- [Vite Documentation](https://vitejs.dev/)
- [API Setup Guide](API_SETUP.md)
- [Implementation Progress](IMPLEMENTATION_PROGRESS.md)

---

## 🆘 Support

For issues or questions:

1. Check this deployment guide
2. Review [API_SETUP.md](API_SETUP.md)
3. Check console logs (View → Toggle Developer Tools)
4. Review [IMPLEMENTATION_PROGRESS.md](IMPLEMENTATION_PROGRESS.md)

---

**Last Updated**: October 27, 2025
**Version**: 1.0.0
**Electron**: 33.2.1
**Node.js**: 18+
