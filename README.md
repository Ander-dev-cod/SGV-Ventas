# Guía de instalación de SGV

## Instalación en Windows

1. Instala [Python 3.12](https://www.python.org/downloads/windows/) y marca **Add python.exe to PATH**.
2. En GitHub, selecciona **Code → Download ZIP**. Extrae el archivo en una carpeta con permisos de escritura.
3. Abre la carpeta que contiene `app.py` y haz doble clic en `INICIAR.bat`. La primera instalación requiere conexión a internet para descargar las dependencias de `requirements.txt`.
4. Espera a que aparezca la ventana de inicio de sesión. La aplicación crea automáticamente la base local `ventas.db` con SQLite.

## Configuración opcional de Oracle

1. Conéctate a un esquema vacío de Oracle desde SQL Developer. El usuario debe poder crear tablas, secuencias y procedimientos.
2. Abre `oracle.sql` y ejecútalo una sola vez como script con **F5**.
3. Abre PowerShell en la carpeta del proyecto. Sustituye el servidor, puerto y servicio del ejemplo por los de tu instalación y ejecuta los siguientes comandos.

```powershell
$env:SGV_DSN = "localhost:1521/XEPDB1"
$credencial = Get-Credential -Message "Ingresa el usuario y la contraseña de Oracle"
$env:SGV_USER = $credencial.UserName
$env:SGV_PASS = $credencial.GetNetworkCredential().Password
.\INICIAR.bat
```

La configuración de Oracle se aplica a esa sesión de PowerShell. Para iniciar de nuevo con SQLite, cierra la sesión y abre `INICIAR.bat` desde el Explorador de archivos.
