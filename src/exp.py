import requests
import json
import random

# --- CONFIGURACIÓN ---
# Asegúrate de que tu n8n esté corriendo en modo de prueba (Test mode).
REGISTER_URL = "http://localhost:5678/webhook-test/e3745af1-d289-43f6-b443-6eea92b47564"
LOGIN_URL = "http://localhost:5678/webhook-test/f12486ee-d55f-4190-8dd9-8c2fb5817419"

def test_registration():
    """
    Simula el envío de datos de un nuevo usuario al webhook de REGISTRO usando datos fijos.
    """
    print("\n--- 🚀 Simulación de Registro de Usuario (Datos Fijos) ---")

    # 1. Definir datos de prueba estáticos
    # Se agrega un número aleatorio al final del nombre y usuario para crear un nuevo usuario cada vez.
    random_id = random.randint(100, 999)
    first_name = "Maria"
    last_name = f"Prueba{random_id}"
    username = f"{first_name}_{last_name}"

    user_data = {
        "first_name": first_name,
        "last_name": last_name,
        "username": username,
        "edad": 35,
        "genero": "Femenino",
        "zona": "Urbano",
        "condicion": "No",
        "condicion_detalle": "No", # Asumimos que si la condición es "No", el detalle también lo es.
        "internet": "Siempre",
        "dispositivo": "Android",
        "password": "passwordSeguro123"
    }

    # 2. Construir el payload final que n8n espera
    payload = {
        "action": "register",
        "data": user_data
    }

    print(f"Enviando los siguientes datos a {REGISTER_URL}:")
    print(json.dumps(payload, indent=2, ensure_ascii=False))

    # 3. Enviar la petición POST
    try:
        response = requests.post(REGISTER_URL, json=payload, timeout=10)
        print("\n--- ✅ Respuesta del Servidor ---")
        print(f"Código de Estado: {response.status_code}")
        try:
            print("Respuesta (JSON):", response.json())
        except json.JSONDecodeError:
            print("Respuesta (Texto):", response.text)

    except requests.exceptions.RequestException as e:
        print(f"\n--- ❌ Error de Conexión ---")
        print(f"No se pudo conectar con el webhook. Asegúrate de que n8n esté corriendo.")
        print(f"Detalle del error: {e}")

def test_login():
    """
    Simula el envío de credenciales al webhook de LOGIN usando datos fijos.
    """
    print("\n--- 🚀 Simulación de Inicio de Sesión (Datos Fijos) ---")

    # 1. Datos de prueba fijos para el login
    payload = {
        "action": "login",
        "username": "Maria_Prueba623", # Usa un usuario que sepas que existe en tu BD
        "password": "password123"
    }

    print(f"Enviando los siguientes datos a {LOGIN_URL}:")
    print(json.dumps(payload, indent=2))

    # 2. Enviar la petición POST
    try:
        response = requests.post(LOGIN_URL, json=payload, timeout=10)
        print("\n--- ✅ Respuesta del Servidor ---")
        print(f"Código de Estado: {response.status_code}")
        try:
            print("Respuesta (JSON):", response.json())
        except json.JSONDecodeError:
            print("Respuesta (Texto):", response.text)

    except requests.exceptions.RequestException as e:
        print(f"\n--- ❌ Error de Conexión ---")
        print(f"No se pudo conectar con el webhook. Asegúrate de que n8n esté corriendo.")
        print(f"Detalle del error: {e}")


if __name__ == "__main__":
    while True:
        print("\n=====================================")
        print("   Simulador de Webhooks para n8n")
        print("=====================================")
        print("1. Probar el webhook de REGISTRO (con datos fijos)")
        print("2. Probar el webhook de LOGIN (con datos fijos)")
        print("3. Salir")
        choice = input("Elige una opción (1, 2, o 3): ")

        if choice == '1':
            test_registration()
        elif choice == '2':
            test_login()
        elif choice == '3':
            print("Saliendo del programa. ¡Adiós!")
            break
        else:
            print("Opción no válida. Por favor, elige 1, 2 o 3.")