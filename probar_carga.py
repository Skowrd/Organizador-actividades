"""Script de prueba de carga concurrente (CP-REND-001: 10 vs 11 usuarios)."""
import concurrent.futures
import time
import urllib.request
import urllib.error

URL = "http://127.0.0.1:8000/ingresar/"


def peticion(usuario_id):
    inicio = time.perf_counter()
    try:
        with urllib.request.urlopen(URL, timeout=5) as resp:
            status = resp.status
    except urllib.error.HTTPError as e:
        status = e.code
    except Exception as e:
        status = f"ERR: {e}"
    duracion = (time.perf_counter() - inicio) * 1000
    return usuario_id, status, round(duracion, 2)


def ejecutar_prueba(n_usuarios):
    print(f"\n--- Ejecutando prueba con {n_usuarios} usuarios concurrentes ---")
    with concurrent.futures.ThreadPoolExecutor(max_workers=n_usuarios) as executor:
        resultados = list(executor.map(peticion, range(1, n_usuarios + 1)))
    for uid, st, ms in resultados:
        print(f"Usuario {uid:02d} -> HTTP {st} | Tiempo: {ms} ms")


if __name__ == "__main__":
    ejecutar_prueba(10)
    ejecutar_prueba(11)
