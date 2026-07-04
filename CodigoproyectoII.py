import pandas as pd
import numpy as np
from geopy.distance import geodesic
import folium

# Variables globales para almacenar los datos
buildings_data = []  # Lista de edificios con sus coordenadas
adj_matrix = None    # Matriz de adyacencia
n_buildings = 0      # Número total de edificios

def validate_adjacency_matrix():
    """Valida que la matriz de adyacencia cumpla con las propiedades de un grafo no dirigido"""
    # Verificar simetría
    is_symmetric = np.allclose(adj_matrix, adj_matrix.T, equal_nan=True)
    
    # Verificar diagonal principal
    diagonal_zeros = np.allclose(np.diag(adj_matrix), np.zeros(n_buildings))
    
    # Verificar que no haya valores negativos
    no_negatives = np.all(adj_matrix >= 0)
    
    if not is_symmetric:
        print("Error: La matriz no es simétrica")
    if not diagonal_zeros:
        print("Error: La diagonal principal debe ser cero")
    if not no_negatives:
        print("Error: Existen distancias negativas")
        
    return is_symmetric and diagonal_zeros and no_negatives

def load_buildings_data(csv_file='edificios_tec.csv'):
    """Carga los datos de los edificios desde el CSV a las variables globales"""
    global buildings_data, adj_matrix, n_buildings
    
    try:
        # Leer el CSV directamente a una lista de diccionarios
        df = pd.read_csv(csv_file)
        buildings_data = df.to_dict('records')
        n_buildings = len(buildings_data)
        
        # Inicializar la matriz de adyacencia
        adj_matrix = np.full((n_buildings, n_buildings), np.inf)
        np.fill_diagonal(adj_matrix, 0)
        
        # Calcular distancias iniciales entre edificios cercanos
        for i in range(n_buildings):
            coord1 = (buildings_data[i]['latitud'], buildings_data[i]['longitud'])
            
            for j in range(i + 1, n_buildings):
                coord2 = (buildings_data[j]['latitud'], buildings_data[j]['longitud'])
                
                # Si los edificios están a menos de 50 metros, considerarlos conectados
                distance = geodesic(coord1, coord2).meters
                if distance <= 50:  # Umbral de conexión
                    adj_matrix[i][j] = distance
                    adj_matrix[j][i] = distance
        
        if not validate_adjacency_matrix():
            print("Advertencia: La matriz de adyacencia tiene problemas de formato")
            
        save_adjacency_matrix()
        return True
        
    except Exception as e:
        print(f"Error al cargar los datos: {e}")
        return False

def save_adjacency_matrix(filename='matriz_adyacencia.txt'):
    """Guarda la matriz de adyacencia en un archivo de texto con formato mejorado y alineación centrada"""
    with open(filename, 'w', encoding='utf-8') as f:
        # Encabezado
        f.write("Matriz de Adyacencia del Campus TEC\n")
        f.write("=" * 120 + "\n\n")
        
        # Configuración de anchos fijos ajustados
        index_width = 4       # Ancho para el índice (aumentado para mejor espaciado)
        value_width = 10      # Ancho para cada valor de distancia (aumentado para mejor alineación)
        name_width = 35       # Ancho para la columna de nombres (aumentado para nombres largos)
        
        # Escribir la fila de índices con mejor alineación
        f.write(" " * name_width)
        for i in range(n_buildings):
            f.write(f"{i:0{index_width}d}".center(value_width))
        f.write("\n")
        
        # Escribir la fila de nombres cortos con mejor alineación
        f.write(" " * name_width)
        for building in buildings_data:
            # Tomar solo los primeros caracteres del nombre y centrarlo
            short_name = building['nombre'][:6]
            f.write(f"{short_name:^{value_width}}")
        f.write("\n")
        
        # Línea separadora más larga para acomodar el nuevo ancho
        f.write("-" * (name_width + value_width * n_buildings) + "\n")
        
        # Escribir la matriz con valores centrados
        for i in range(n_buildings):
            # Nombre del edificio con índice, alineado a la izquierda
            building_name = f"{i:02d}.{buildings_data[i]['nombre']}"
            if len(building_name) > (name_width - 2):
                building_name = building_name[:(name_width - 3)] + "..."
            f.write(f"{building_name:<{name_width}}")
            
            # Valores de la matriz centrados
            for j in range(n_buildings):
                if adj_matrix[i][j] == np.inf:
                    f.write(f"{'inf':^{value_width}}")
                else:
                    f.write(f"{adj_matrix[i][j]:^{value_width}.1f}")
            f.write("\n")


def show_adjacency_matrix():
    """Muestra la matriz de adyacencia de forma más legible en consola"""
    print("\nMatriz de Adyacencia (distancias en metros):")
    print("=" * 100)
    
    headers = [f"{i:02d}.{building['nombre']:<20}" for i, building in enumerate(buildings_data)]
    print("      " + " ".join(f"{h:<8}" for h in headers))
    
    # Valores de la matriz
    for i in range(n_buildings):
        print(f"{i:02d}.{buildings_data[i]['nombre']:<20}", end="")
        for j in range(n_buildings):
            if adj_matrix[i][j] == np.inf:
                print("   inf  ", end="")
            else:
                print(f"{adj_matrix[i][j]:7.1f}", end="")
        print()

def create_map():
    """Crea y guarda un mapa con los edificios y sus conexiones"""
    # Calcular el centro del mapa
    center_lat = sum(b['latitud'] for b in buildings_data) / n_buildings
    center_lon = sum(b['longitud'] for b in buildings_data) / n_buildings
    
    # Crear mapa
    m = folium.Map(location=[center_lat, center_lon], zoom_start=17)
    
    # Añadir edificios con información mejorada
    for i, building in enumerate(buildings_data):
        # Crear contenido del popup con más información
        popup_content = f"""
        <div style='font-family: Arial; min-width: 180px;'>
            <h4 style='margin: 0;'>{i:02d}. {building['nombre']}</h4>
            <hr style='margin: 4px 0;'>
            <p style='margin: 0;'>
                Lat: {building['latitud']:.6f}<br>
                Lon: {building['longitud']:.6f}
            </p>
        </div>
        """
        
        folium.Marker(
            [building['latitud'], building['longitud']],
            popup=folium.Popup(popup_content, max_width=300),
            tooltip=f"{i:02d}. {building['nombre']}",
            icon=folium.Icon(color='red', icon='info-sign')
        ).add_to(m)
    
    # Añadir conexiones con estilo mejorado
    for i in range(n_buildings):
        for j in range(i + 1, n_buildings):
            if adj_matrix[i][j] != np.inf:
                # Crear línea con información de distancia
                line = folium.PolyLine(
                    locations=[
                        [buildings_data[i]['latitud'], buildings_data[i]['longitud']],
                        [buildings_data[j]['latitud'], buildings_data[j]['longitud']]
                    ],
                    weight=2,
                    color='blue',
                    opacity=0.8,
                    popup=f'Distancia: {adj_matrix[i][j]:.1f}m'
                ).add_to(m)
    
    # Guardar mapa
    m.save('mapa_tec.html')

def shortest_path(start_idx, end_idx):
    """Implementa Dijkstra para encontrar el camino más corto entre dos edificios"""
    if not (0 <= start_idx < n_buildings and 0 <= end_idx < n_buildings):
        return [], np.inf
        
    distances = np.full(n_buildings, np.inf)
    distances[start_idx] = 0
    previous = np.full(n_buildings, -1)
    unvisited = set(range(n_buildings))
    
    while unvisited:
        # Encontrar el nodo no visitado con la menor distancia
        current = min(unvisited, key=lambda x: distances[x])
        
        if current == end_idx:
            break
            
        unvisited.remove(current)
        
        # Actualizar distancias a los vecinos
        for neighbor in range(n_buildings):
            if neighbor in unvisited and adj_matrix[current][neighbor] != np.inf:
                distance = distances[current] + adj_matrix[current][neighbor]
                if distance < distances[neighbor]:
                    distances[neighbor] = distance
                    previous[neighbor] = current
    
    if distances[end_idx] == np.inf:
        return [], np.inf
        
    # Reconstruir el camino
    path = []
    current = end_idx
    while current != -1:
        path.append(current)
        current = previous[current]
    path.reverse()
    
    return path, distances[end_idx]

def add_building(name, lat, lon, connections):
    """Añade un nuevo edificio con sus conexiones"""
    global buildings_data, adj_matrix, n_buildings
    
    try:
        # Validar datos de entrada
        if not name or not isinstance(lat, (int, float)) or not isinstance(lon, (int, float)):
            raise ValueError("Datos de entrada inválidos")
            
        # Añadir nuevo edificio a la lista
        buildings_data.append({
            'nombre': name,
            'latitud': lat,
            'longitud': lon
        })
        
        # Expandir matriz de adyacencia
        new_matrix = np.full((n_buildings + 1, n_buildings + 1), np.inf)
        new_matrix[:n_buildings, :n_buildings] = adj_matrix
        np.fill_diagonal(new_matrix, 0)
        
        # Añadir conexiones
        new_idx = n_buildings
        for building_idx, distance in connections:
            if not (0 <= building_idx < n_buildings):
                raise ValueError(f"Índice de edificio inválido: {building_idx}")
            if distance <= 0:
                raise ValueError(f"Distancia inválida: {distance}")
                
            new_matrix[new_idx][building_idx] = distance
            new_matrix[building_idx][new_idx] = distance
        
        adj_matrix = new_matrix
        n_buildings += 1
        
        # Guardar cambios
        df = pd.DataFrame(buildings_data)
        df.to_csv('edificios_tec.csv', index=False)
        save_adjacency_matrix()
        create_map()
        
        return new_idx
        
    except Exception as e:
        print(f"Error al añadir edificio: {e}")
        return -1

def disconnect_building(building_idx):
    """Desconecta un edificio estableciendo sus conexiones a infinito"""
    if not (0 <= building_idx < n_buildings):
        return False
        
    # Desconectar el edificio
    adj_matrix[building_idx, :] = np.inf
    adj_matrix[:, building_idx] = np.inf
    adj_matrix[building_idx][building_idx] = 0
    
    # Guardar cambios
    save_adjacency_matrix()
    create_map()
    return True

def main():
    # Cargar datos iniciales
    if not load_buildings_data():
        print("Error al iniciar el sistema")
        return
        
    while True:
        print("\n=== Sistema de Gestión del Campus TEC ===")
        print("1. Mostrar matriz de adyacencia")
        print("2. Ver mapa actual")
        print("3. Calcular ruta más corta entre edificios")
        print("4. Añadir nuevo edificio")
        print("5. Desconectar edificio")
        print("6. Salir")
        print("=" * 40)
        
        choice = input("Seleccione una opción: ")
        
        if choice == '1':
            show_adjacency_matrix()
        
        elif choice == '2':
            create_map()
            print("\nMapa actualizado y guardado en 'mapa_tec.html'")
            print("Abra el archivo en su navegador para visualizarlo")
        
        elif choice == '3':
            print("\nEdificios disponibles:")
            for i, building in enumerate(buildings_data):
                print(f"{i:02d}. {building['nombre']}")
            
            try:
                start = int(input("\nSeleccione edificio de origen (número): "))
                end = int(input("Seleccione edificio de destino (número): "))
                
                path, distance = shortest_path(start, end)
                
                if not path:
                    print("\nNo existe ruta entre estos edificios")
                else:
                    print("\nRuta más corta:")
                    path_names = [f"{i:02d}.{buildings_data[i]['nombre']}" for i in path]
                    print(" -> ".join(path_names))
                    print(f"Distancia total: {distance:.1f} metros")
            except ValueError:
                print("Entrada inválida")
        
        elif choice == '4':
            try:
                name = input("\nNombre del nuevo edificio: ")
                lat = float(input("Latitud: "))
                lon = float(input("Longitud: "))
                
                print("\nEdificios disponibles para conexiones:")
                for i, building in enumerate(buildings_data):
                    print(f"{i:02d}. {building['nombre']}")
                
                connections = []
                while True:
                    conn = input("\nAñadir conexión con edificio (número) o 'fin' para terminar: ")
                    if conn.lower() == 'fin':
                        break
                        
                    building_idx = int(conn)
                    if not (0 <= building_idx < n_buildings):
                        print("Índice de edificio no válido")
                        continue
                        
                    distance = float(input("Distancia en metros: "))
                    if distance <= 0:
                        print("La distancia debe ser positiva")
                        continue
                        
                    connections.append((building_idx, distance))
                
                new_idx = add_building(name, lat, lon, connections)
                if new_idx >= 0:
                    print(f"\nEdificio añadido exitosamente con índice {new_idx:02d}")
                else:
                    print("\nError al añadir el edificio")
                    
            except ValueError:
                print("Entrada inválida")
        
        elif choice == '5':
            print("\nEdificios disponibles:")
            for i, building in enumerate(buildings_data):
                print(f"{i:02d}. {building['nombre']}")
            
            try:
                idx = int(input("\nSeleccione edificio a desconectar (número): "))
                if disconnect_building(idx):
                    print("Edificio desconectado exitosamente")
                else:
                    print("Error al desconectar el edificio")
            except ValueError:
                print("Entrada inválida")
        
        elif choice == '6':
            print("\n¡Hasta luego!")
            break
        
        else:
            print("\nOpción no válida")

if __name__ == "__main__":
    main()