import requests
import json
import os
import sys
import shutil
import zipfile
import datetime
import subprocess
from pathlib import Path

class UpdateManager:
    """Gestor de actualizaciones desde GitHub."""
    
    def __init__(self, current_version, app_name="ModaSoft POS"):
        self.current_version = current_version
        self.app_name = app_name
        self.backup_dir = None
        
    def is_frozen(self):
        """Detecta si se está ejecutando como EXE compilado."""
        return getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS')
        
    def check_for_updates(self, repo_url):
        """
        Verifica si hay actualizaciones disponibles en GitHub.
        repo_url: formato 'usuario/repositorio'
        Retorna: (hay_update, info_release) o (False, None) si hay error
        """
        try:
            api_url = f"https://api.github.com/repos/{repo_url}/releases/latest"
            response = requests.get(api_url, timeout=10)
            
            if response.status_code != 200:
                return False, f"Error al consultar GitHub: {response.status_code}"
            
            release_data = response.json()
            latest_version = release_data.get('tag_name', '').lstrip('v')
            
            if not latest_version:
                return False, "No se encontró versión en el release"
            
            # Comparar versiones
            if self.compare_versions(self.current_version, latest_version):
                info = {
                    'version': latest_version,
                    'name': release_data.get('name', ''),
                    'body': release_data.get('body', 'Sin notas de versión'),
                    'published_at': release_data.get('published_at', ''),
                    'assets': release_data.get('assets', [])
                }
                
                # Si es EXE, buscar asset .exe. Si no, usar zipball
                if self.is_frozen():
                    # Buscar instalador .exe en los assets
                    exe_asset = None
                    for asset in info['assets']:
                        if asset['name'].lower().endswith('.exe'):
                            exe_asset = asset
                            break
                    
                    if exe_asset:
                        info['download_url'] = exe_asset['browser_download_url']
                        info['download_name'] = exe_asset['name']
                        info['download_size'] = asset['size']
                        info['is_installer'] = True
                    else:
                        return False, "No se encontró instalador .exe en el release"
                else:
                    # Modo Python: usar zipball
                    info['download_url'] = release_data.get('zipball_url', '')
                    info['is_installer'] = False
                
                return True, info
            else:
                return False, "Ya estás en la última versión"
                
        except requests.exceptions.RequestException as e:
            return False, f"Error de conexión: {str(e)}"
        except Exception as e:
            return False, f"Error inesperado: {str(e)}"
    
    def compare_versions(self, current, latest):
        """
        Compara dos versiones en formato semántico (MAJOR.MINOR.PATCH).
        Retorna True si latest > current.
        """
        try:
            def parse_version(v):
                return tuple(map(int, v.split('.')))
            
            current_parts = parse_version(current)
            latest_parts = parse_version(latest)
            
            return latest_parts > current_parts
        except:
            return False
    
    def download_installer(self, download_url, filename, callback=None):
        """
        Descarga el instalador .exe desde GitHub.
        callback: función opcional para reportar progreso callback(bytes_descargados, total_bytes)
        Retorna: ruta al archivo descargado o None si falla
        """
        try:
            response = requests.get(download_url, stream=True, timeout=30)
            
            if response.status_code != 200:
                return None
            
            total_size = int(response.headers.get('content-length', 0))
            downloaded = 0
            
            # Crear carpeta temporal
            temp_dir = Path("temp_updates")
            temp_dir.mkdir(exist_ok=True)
            
            installer_path = temp_dir / filename
            
            with open(installer_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)
                        if callback:
                            callback(downloaded, total_size)
            
            return str(installer_path)
            
        except Exception as e:
            print(f"Error descargando instalador: {e}")
            return None
    
    def run_installer_and_exit(self, installer_path):
        """
        Ejecuta el instalador y cierra la aplicación actual.
        Retorna: (éxito, mensaje)
        """
        try:
            if not Path(installer_path).exists():
                return False, "El instalador no existe"
            
            # Ejecutar instalador en modo silencioso o interactivo
            # Para Inno Setup: /SILENT o /VERYSILENT para instalación automática
            # Sin parámetros: wizard completo
            subprocess.Popen([installer_path], shell=True)
            
            return True, "Instalador ejecutado. La aplicación se cerrará."
            
        except Exception as e:
            return False, f"Error al ejecutar instalador: {str(e)}"
    
    def download_update(self, download_url, callback=None):
        """
        Descarga el archivo ZIP del release (modo Python).
        callback: función opcional para reportar progreso callback(bytes_descargados, total_bytes)
        Retorna: ruta al archivo descargado o None si falla
        """
        try:
            response = requests.get(download_url, stream=True, timeout=30)
            
            if response.status_code != 200:
                return None
            
            total_size = int(response.headers.get('content-length', 0))
            downloaded = 0
            
            # Crear carpeta temporal
            temp_dir = Path("temp_updates")
            temp_dir.mkdir(exist_ok=True)
            
            zip_path = temp_dir / f"update_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.zip"
            
            with open(zip_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)
                        if callback:
                            callback(downloaded, total_size)
            
            return str(zip_path)
            
        except Exception as e:
            print(f"Error descargando actualización: {e}")
            return None
    
    def create_backup(self):
        """
        Crea un backup de los archivos actuales (solo .py).
        Retorna: ruta al directorio de backup o None si falla
        """
        try:
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_path = Path(f"backup_{timestamp}")
            backup_path.mkdir(exist_ok=True)
            
            # Copiar todos los archivos .py
            for py_file in Path(".").glob("*.py"):
                shutil.copy2(py_file, backup_path / py_file.name)
            
            self.backup_dir = str(backup_path)
            return str(backup_path)
            
        except Exception as e:
            print(f"Error creando backup: {e}")
            return None
    
    def apply_update(self, zip_path):
        """
        Aplica la actualización desde el archivo ZIP (solo modo Python).
        Retorna: (éxito, mensaje)
        """
        try:
            # 1. Crear backup
            backup = self.create_backup()
            if not backup:
                return False, "Error al crear backup"
            
            # 2. Extraer ZIP a carpeta temporal
            extract_dir = Path("temp_extract")
            if extract_dir.exists():
                shutil.rmtree(extract_dir)
            extract_dir.mkdir()
            
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                zip_ref.extractall(extract_dir)
            
            # 3. El ZIP de GitHub tiene una carpeta raíz con nombre aleatorio
            # Encontrar esa carpeta
            root_folders = [f for f in extract_dir.iterdir() if f.is_dir()]
            if not root_folders:
                return False, "ZIP inválido: no se encontró carpeta raíz"
            
            source_dir = root_folders[0]
            
            # 4. Copiar archivos .py (evitar sobreescribir BD)
            files_updated = 0
            for py_file in source_dir.glob("*.py"):
                try:
                    shutil.copy2(py_file, Path(".") / py_file.name)
                    files_updated += 1
                except Exception as e:
                    print(f"Error copiando {py_file.name}: {e}")
            
            # 5. Limpiar temporales
            shutil.rmtree(extract_dir)
            Path(zip_path).unlink()
            
            return True, f"Actualización aplicada correctamente. {files_updated} archivos actualizados."
            
        except Exception as e:
            # Si falla, intentar rollback
            if self.backup_dir:
                self.rollback_update()
            return False, f"Error aplicando actualización: {str(e)}"
    
    def rollback_update(self):
        """
        Restaura los archivos desde el backup más reciente.
        Retorna: (éxito, mensaje)
        """
        try:
            if not self.backup_dir or not Path(self.backup_dir).exists():
                # Buscar backup más reciente
                backups = sorted(Path(".").glob("backup_*"), reverse=True)
                if not backups:
                    return False, "No se encontró ningún backup"
                self.backup_dir = str(backups[0])
            
            backup_path = Path(self.backup_dir)
            files_restored = 0
            
            for py_file in backup_path.glob("*.py"):
                try:
                    shutil.copy2(py_file, Path(".") / py_file.name)
                    files_restored += 1
                except Exception as e:
                    print(f"Error restaurando {py_file.name}: {e}")
            
            return True, f"Rollback completado. {files_restored} archivos restaurados."
            
        except Exception as e:
            return False, f"Error en rollback: {str(e)}"
