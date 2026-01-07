import { app, BrowserWindow, ipcMain, dialog } from 'electron'
import { spawn, ChildProcess } from 'child_process'
import path from 'path'
import fs from 'fs'

let mainWindow: BrowserWindow | null = null
let pythonProcess: ChildProcess | null = null

const ENGINE_PORT = 8765
const ENGINE_URL = `http://localhost:${ENGINE_PORT}`

// Start Python engine
function startEngine(): Promise<void> {
  return new Promise((resolve, reject) => {
    const enginePath = path.join(__dirname, '../../engine')

    // Try to find Python
    const pythonCmd = process.platform === 'win32' ? 'python' : 'python3'

    pythonProcess = spawn(pythonCmd, [
      '-m', 'uvicorn',
      'src.api.main:app',
      '--host', '127.0.0.1',
      '--port', ENGINE_PORT.toString()
    ], {
      cwd: enginePath,
      stdio: ['pipe', 'pipe', 'pipe']
    })

    pythonProcess.stdout?.on('data', (data) => {
      console.log(`Engine: ${data}`)
      if (data.toString().includes('Uvicorn running')) {
        resolve()
      }
    })

    pythonProcess.stderr?.on('data', (data) => {
      console.error(`Engine error: ${data}`)
      // Uvicorn logs to stderr
      if (data.toString().includes('Uvicorn running')) {
        resolve()
      }
    })

    pythonProcess.on('error', (err) => {
      console.error('Failed to start engine:', err)
      reject(err)
    })

    pythonProcess.on('exit', (code) => {
      console.log(`Engine exited with code ${code}`)
      pythonProcess = null
    })

    // Timeout after 30 seconds
    setTimeout(() => {
      resolve() // Try to continue anyway
    }, 30000)
  })
}

// Stop Python engine
function stopEngine() {
  if (pythonProcess) {
    pythonProcess.kill()
    pythonProcess = null
  }
}

// Create main window
function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1400,
    height: 900,
    minWidth: 1000,
    minHeight: 600,
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false
    },
    titleBarStyle: 'hiddenInset',
    backgroundColor: '#1a1a2e'
  })

  // Load app
  if (process.env.NODE_ENV === 'development' || process.env.VITE_DEV_SERVER_URL) {
    mainWindow.loadURL(process.env.VITE_DEV_SERVER_URL || 'http://localhost:5173')
    mainWindow.webContents.openDevTools()
  } else {
    mainWindow.loadFile(path.join(__dirname, '../dist/index.html'))
  }

  mainWindow.on('closed', () => {
    mainWindow = null
  })
}

// IPC handlers
ipcMain.handle('dialog:openFile', async () => {
  const result = await dialog.showOpenDialog(mainWindow!, {
    properties: ['openFile'],
    filters: [
      { name: 'Audio', extensions: ['mp3', 'wav', 'm4a', 'flac', 'ogg'] }
    ]
  })
  return result.filePaths[0] || null
})

ipcMain.handle('dialog:saveFile', async (_, defaultName: string) => {
  const result = await dialog.showSaveDialog(mainWindow!, {
    defaultPath: defaultName,
    filters: [
      { name: 'WAV Audio', extensions: ['wav'] },
      { name: 'MP3 Audio', extensions: ['mp3'] }
    ]
  })
  return result.filePath || null
})

ipcMain.handle('engine:url', () => ENGINE_URL)

ipcMain.handle('fs:exists', (_, filePath: string) => {
  return fs.existsSync(filePath)
})

// App lifecycle
app.whenReady().then(async () => {
  console.log('Starting Dance Audio Engineer...')

  try {
    await startEngine()
    console.log('Engine started')
  } catch (err) {
    console.error('Failed to start engine:', err)
  }

  createWindow()

  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) {
      createWindow()
    }
  })
})

app.on('window-all-closed', () => {
  stopEngine()
  if (process.platform !== 'darwin') {
    app.quit()
  }
})

app.on('before-quit', () => {
  stopEngine()
})
