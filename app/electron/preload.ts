import { contextBridge, ipcRenderer } from 'electron'

// Expose protected methods to renderer
contextBridge.exposeInMainWorld('electronAPI', {
  openFile: () => ipcRenderer.invoke('dialog:openFile'),
  saveFile: (defaultName: string) => ipcRenderer.invoke('dialog:saveFile', defaultName),
  getEngineUrl: () => ipcRenderer.invoke('engine:url'),
  fileExists: (path: string) => ipcRenderer.invoke('fs:exists', path)
})

// Type definitions for TypeScript
declare global {
  interface Window {
    electronAPI: {
      openFile: () => Promise<string | null>
      saveFile: (defaultName: string) => Promise<string | null>
      getEngineUrl: () => Promise<string>
      fileExists: (path: string) => Promise<boolean>
    }
  }
}
