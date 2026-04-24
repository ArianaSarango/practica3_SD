from flask import Flask, render_template, request, redirect, url_for
import threading
import time
import random

app = Flask(__name__)

# EJERCICIO 1: MUTEX (TAQUILLA)
class Taquilla:
    def __init__(self):
        self.boletos_vendidos = 0
        self.mutex = threading.Lock() # El candado

    def vender(self, m_ventas):
        for _ in range(m_ventas):
            with self.mutex:  # No se puede tocar el contador si otro lo está usando
                self.boletos_vendidos += 1 # El contador

# EJERCICIO 2: SEMÁFOROS (GIMNASIO)

gym_logs = []
def entrenamiento_atleta(id_atleta, semaforo):
    gym_logs.append(f"Atleta {id_atleta}: esperando máquina...")
    with semaforo: # Controla el acceso
        gym_logs.append(f"Atleta {id_atleta}: usando máquina (en uso)")
        time.sleep(0.1) # Simula uso 
    gym_logs.append(f"Atleta {id_atleta}: liberó máquina.")

# EJERCICIO 3: PRODUCTOR-CONSUMIDOR (PANADERÍA)
buffer_panaderia = []
CAPACIDAD_VITRINA = 10
prod_cons_results = {"producidos": 0, "consumidos": 0}

def panadero(vacio, lleno, mtx, iteraciones):
    for _ in range(iteraciones):
        vacio.acquire() # Esperar espacio
        with mtx:
            buffer_panaderia.append("Pan")
            prod_cons_results["producidos"] += 1
        lleno.release() # Avisar que hay pan 

def cliente(vacio, lleno, mtx, iteraciones):
    for _ in range(iteraciones):
        lleno.acquire() # Esperar pan
        with mtx:
            if buffer_panaderia:
                buffer_panaderia.pop()
                prod_cons_results["consumidos"] += 1
        vacio.release() # Avisar espacio libre

# EJERCICIO 4: LECTORES-ESCRITORES (TABLÓN DE NOTAS)
tablon_logs = []

def estudiante_lector(id_estudiante, orden_llegada, mutex_lectores, sem_escritor, state):
    tablon_logs.append(f"Estudiante {id_estudiante}: llega al tablón.")
    
    orden_llegada.acquire()
    with mutex_lectores:
        state['cant_lectores'] += 1
        if state['cant_lectores'] == 1:
            sem_escritor.acquire() # Si soy el primero, pido la llave
    orden_llegada.release()
    
    tablon_logs.append(f"Estudiante {id_estudiante}: está leyendo.")
    time.sleep(0.05)
    tablon_logs.append(f"Estudiante {id_estudiante}: terminó de leer y se va.")
    
    with mutex_lectores:
        state['cant_lectores'] -= 1
        if state['cant_lectores'] == 0:
            sem_escritor.release() # Si soy el último, devuelvo la llave

def profesor_escritor(id_profesor, orden_llegada, sem_escritor):
    tablon_logs.append(f"Profesor {id_profesor}: llega al tablón (quiere escribir).")
    
    orden_llegada.acquire()
    sem_escritor.acquire() # El escritor siempre pide la llave exclusiva
    orden_llegada.release()
    
    tablon_logs.append(f"Profesor {id_profesor}: está ESCRIBIENDO en el tablón.")
    time.sleep(0.1)
    tablon_logs.append(f"Profesor {id_profesor}: terminó de escribir y se va.")
    
    sem_escritor.release()

# EJERCICIO 5: BARRERA DE SINCRONIZACIÓN (LLAMADA DE LISTA)
barrera_logs = []

def hilo_barrera(id_hilo, mtx_barrera, var_cond_barrera, state, n_total):
    barrera_logs.append(f"Hilo {id_hilo}: llega a la barrera.")
    
    with mtx_barrera: # Paso 1: Poner candado
        state['contador'] += 1
        
        if state['contador'] == n_total:
            # Paso 2: El último hilo despierta a todos
            barrera_logs.append(f"Hilo {id_hilo}: es el último. ¡Despierta a todos!")
            var_cond_barrera.notify_all()
        else:
            # Paso 3: Los demás se duermen
            barrera_logs.append(f"Hilo {id_hilo}: esperando en la barrera...")
            while state['contador'] < n_total:
                var_cond_barrera.wait()
            barrera_logs.append(f"Hilo {id_hilo}: fue despertado y avanza.")

# EJERCICIO 6: COMPARATIVA DE RENDIMIENTO (SECUENCIAL VS CONCURRENTE)
def tarea_pesada_io():
    # Simula una tarea I/O bound (petición de red, lectura de disco, etc.)
    time.sleep(0.1)


@app.route('/')
def index():
    return render_template('index.html', results=None)

@app.route('/ejecutar/<tipo>')
def ejecutar(tipo):
    res = {"tipo": tipo}
    
    if tipo == 'mutex':
        num_hilos = int(request.args.get('hilos', 5))
        num_ventas = int(request.args.get('ventas', 1000000))
        t = Taquilla()
        hilos = [threading.Thread(target=t.vender, args=(num_ventas,)) for _ in range(num_hilos)]
        start = time.time()
        for h in hilos: h.start()
        for h in hilos: h.join()
        res.update({"esperada": num_hilos * num_ventas, "obtenida": t.boletos_vendidos, "tiempo": round(time.time()-start, 4)})

    elif tipo == 'semaforo':
        global gym_logs
        gym_logs = []
        num_maquinas = int(request.args.get('maquinas', 3))
        num_atletas = int(request.args.get('atletas', 5))
        sem = threading.Semaphore(num_maquinas) # Máximo N máquinas
        hilos = [threading.Thread(target=entrenamiento_atleta, args=(i, sem)) for i in range(1, num_atletas + 1)]
        start = time.time()
        for h in hilos: h.start()
        for h in hilos: h.join()
        res.update({"logs": gym_logs, "maquinas": num_maquinas, "tiempo": round(time.time()-start, 4)})

    elif tipo == 'prod_cons':
        global prod_cons_results
        prod_cons_results = {"producidos": 0, "consumidos": 0}
        capacidad = int(request.args.get('capacidad', CAPACIDAD_VITRINA))
        iteraciones = int(request.args.get('iteraciones', 20))
        v = threading.Semaphore(capacidad)
        l = threading.Semaphore(0)
        m = threading.Lock()
        p = threading.Thread(target=panadero, args=(v, l, m, iteraciones))
        c = threading.Thread(target=cliente, args=(v, l, m, iteraciones))
        start = time.time()
        p.start(); c.start()
        p.join(); c.join()
        res.update({"producidos": iteraciones, "consumidos": iteraciones, "buffer": len(buffer_panaderia), "tiempo": round(time.time()-start, 4)})

    elif tipo == 'lectores_escritores':
        global tablon_logs
        tablon_logs = []
        state = {'cant_lectores': 0}
        num_lectores = int(request.args.get('lectores', 5))
        num_escritores = int(request.args.get('escritores', 2))
        
        orden_llegada = threading.Semaphore(1)
        mutex_lectores = threading.Lock()
        sem_escritor = threading.Semaphore(1)
        
        hilos = []
        for i in range(1, num_lectores + 1):
            hilos.append(threading.Thread(target=estudiante_lector, args=(i, orden_llegada, mutex_lectores, sem_escritor, state)))
        for i in range(1, num_escritores + 1):
            hilos.append(threading.Thread(target=profesor_escritor, args=(i, orden_llegada, sem_escritor)))
            
        random.shuffle(hilos) # Mezclamos para simular llegadas aleatorias
        start = time.time()
        for h in hilos: h.start()
        for h in hilos: h.join()
        res.update({"logs": tablon_logs, "lectores": num_lectores, "escritores": num_escritores, "tiempo": round(time.time()-start, 4)})

    elif tipo == 'barrera':
        global barrera_logs
        barrera_logs = []
        state = {'contador': 0}
        n_total = int(request.args.get('hilos', 5))
        
        mtx_barrera = threading.Lock()
        var_cond_barrera = threading.Condition(mtx_barrera)
        
        hilos = []
        for i in range(1, n_total + 1):
            hilos.append(threading.Thread(target=hilo_barrera, args=(i, mtx_barrera, var_cond_barrera, state, n_total)))
            
        start = time.time()
        for h in hilos: h.start()
        for h in hilos: h.join()
        res.update({"logs": barrera_logs, "hilos_totales": n_total, "tiempo": round(time.time()-start, 4)})

    elif tipo == 'rendimiento':
        resultados_comp = []
        
        def evaluar(sec, conc, razon_sec, razon_conc):
            if sec <= conc:
                return f"Secuencial ({razon_sec})"
            else:
                return f"Concurrente ({razon_conc})"

        # --- 1. Mutex ---
        start = time.time()
        boletos = 0
        for _ in range(5 * 100000): # Escalamiento reducido para no bloquear
            boletos += 1
        t_sec_1 = time.time() - start
        
        t_mutex = Taquilla()
        start = time.time()
        hilos = [threading.Thread(target=t_mutex.vender, args=(100000,)) for _ in range(5)]
        for h in hilos: h.start()
        for h in hilos: h.join()
        t_conc_1 = time.time() - start
        resultados_comp.append({
            "ejercicio": "1. Mutex (Taquilla)", "sec": round(t_sec_1, 4), "conc": round(t_conc_1, 4), 
            "conclusion": evaluar(t_sec_1, t_conc_1, "Más rápida. Sin overhead", "Paralelo")
        })

        # --- 2. Semáforos ---
        start = time.time()
        for _ in range(5): time.sleep(0.1)
        t_sec_2 = time.time() - start
        
        start = time.time()
        sem = threading.Semaphore(3)
        hilos = [threading.Thread(target=entrenamiento_atleta, args=(i, sem)) for i in range(5)]
        for h in hilos: h.start()
        for h in hilos: h.join()
        t_conc_2 = time.time() - start
        resultados_comp.append({
            "ejercicio": "2. Semáforos (Gimnasio)", "sec": round(t_sec_2, 4), "conc": round(t_conc_2, 4),
            "conclusion": evaluar(t_sec_2, t_conc_2, "Sin overhead", "Más rápida. I/O en paralelo")
        })

        # --- 3. Productor-Consumidor ---
        start = time.time()
        buf = []
        for _ in range(20): buf.append("Pan")
        for _ in range(20): buf.pop()
        t_sec_3 = time.time() - start
        
        start = time.time()
        v = threading.Semaphore(10)
        l = threading.Semaphore(0)
        m = threading.Lock()
        p = threading.Thread(target=panadero, args=(v, l, m, 20))
        c = threading.Thread(target=cliente, args=(v, l, m, 20))
        p.start(); c.start()
        p.join(); c.join()
        t_conc_3 = time.time() - start
        resultados_comp.append({
            "ejercicio": "3. Productor-Consumidor", "sec": round(t_sec_3, 4), "conc": round(t_conc_3, 4),
            "conclusion": evaluar(t_sec_3, t_conc_3, "Más rápida. Sin cambios de contexto", "Paralelo")
        })

        # --- 4. Lectores-Escritores ---
        start = time.time()
        for _ in range(5): time.sleep(0.05)
        for _ in range(2): time.sleep(0.1)
        t_sec_4 = time.time() - start
        
        state4 = {'cant_lectores': 0}
        orden_llegada = threading.Semaphore(1)
        mutex_lectores = threading.Lock()
        sem_escritor = threading.Semaphore(1)
        hilos = []
        for i in range(5): hilos.append(threading.Thread(target=estudiante_lector, args=(i, orden_llegada, mutex_lectores, sem_escritor, state4)))
        for i in range(2): hilos.append(threading.Thread(target=profesor_escritor, args=(i, orden_llegada, sem_escritor)))
        start = time.time()
        for h in hilos: h.start()
        for h in hilos: h.join()
        t_conc_4 = time.time() - start
        resultados_comp.append({
            "ejercicio": "4. Lectores-Escritores", "sec": round(t_sec_4, 4), "conc": round(t_conc_4, 4),
            "conclusion": evaluar(t_sec_4, t_conc_4, "Sin overhead", "Más rápida. Múltiples lecturas simultáneas")
        })

        # --- 5. Barrera ---
        start = time.time()
        t_sec_5 = time.time() - start
        
        state5 = {'contador': 0}
        mtx_barrera = threading.Lock()
        var_cond_barrera = threading.Condition(mtx_barrera)
        hilos = [threading.Thread(target=hilo_barrera, args=(i, mtx_barrera, var_cond_barrera, state5, 5)) for i in range(5)]
        start = time.time()
        for h in hilos: h.start()
        for h in hilos: h.join()
        t_conc_5 = time.time() - start
        resultados_comp.append({
            "ejercicio": "5. Barrera de Sincronización", "sec": round(t_sec_5, 4), "conc": round(t_conc_5, 4),
            "conclusion": evaluar(t_sec_5, t_conc_5, "Más rápida. Cero coordinación", "Paralelo")
        })

        res.update({"tabla": resultados_comp})

    return render_template('index.html', results=res)

if __name__ == '__main__':
    app.run(debug=True, port=5500)