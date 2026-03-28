// ==================== КОНФИГУРАЦИЯ ====================
const API_URL = 'http://localhost:5000';
const SOCKET_URL = 'http://localhost:5000';
const SKIN_SIZE = 64;

// ==================== СОСТОЯНИЕ ====================
const state = {
    user: null,
    currentSkinId: 1,
    pixels: {}, // { "x,y": { color, user_id, created_at } }
    selectedColor: '#ff0000',
    cooldown: 0,
    lastPixelTime: null,
    socket: null,
    history: [],
    threeScene: null,
    threeRenderer: null,
    threeCamera: null,
    skinMesh: null,
    isAutoRotating: true
};

// ==================== ИНИЦИАЛИЗАЦИЯ ====================
document.addEventListener('DOMContentLoaded', () => {
    initSocket();
    initCanvas();
    init3D();
    initEventListeners();
    loadUser();
    loadSkins();
});

// ==================== SOCKET ====================
function initSocket() {
    state.socket = io(SOCKET_URL, {
        transports: ['websocket', 'polling'],
        reconnection: true,
        reconnectionDelay: 1000,
        reconnectionAttempts: 10
    });

    state.socket.on('connect', () => {
        console.log('Подключено к WebSocket');
        if (state.currentSkinId) {
            state.socket.emit('join_skin', { skin_id: state.currentSkinId });
        }
    });

    state.socket.on('disconnect', () => {
        console.log('Отключено от WebSocket');
    });

    state.socket.on('skin_state', (pixelsData) => {
        state.pixels = pixelsData;
        renderCanvas();
        updateSkinTexture();
    });

    state.socket.on('pixel_placed', (pixelData) => {
        const key = `${pixelData.x},${pixelData.y}`;
        state.pixels[key] = {
            color: pixelData.color,
            user_id: pixelData.user_id,
            created_at: new Date().toISOString()
        };
        
        renderCanvas();
        updateSkinTexture();
        addToHistory(pixelData);
    });
}

// ==================== CANVAS ====================
function initCanvas() {
    const canvas = document.getElementById('skin-canvas');
    const ctx = canvas.getContext('2d');
    
    // Отключаем сглаживание для пиксель-арта
    ctx.imageSmoothingEnabled = false;
    
    canvas.addEventListener('click', handleCanvasClick);
    canvas.addEventListener('mousemove', handleCanvasMouseMove);
}

function handleCanvasClick(e) {
    if (state.cooldown > 0) {
        showNotification('Подождите окончания задержки!', 'warning');
        return;
    }
    
    const canvas = document.getElementById('skin-canvas');
    const rect = canvas.getBoundingClientRect();
    const scaleX = canvas.width / rect.width;
    const scaleY = canvas.height / rect.height;
    
    const x = Math.floor((e.clientX - rect.left) * scaleX / SKIN_SIZE);
    const y = Math.floor((e.clientY - rect.top) * scaleY / SKIN_SIZE);
    
    if (x >= 0 && x < SKIN_SIZE && y >= 0 && y < SKIN_SIZE) {
        placePixel(x, y);
    }
}

function handleCanvasMouseMove(e) {
    // Можно добавить подсветку текущего пикселя
}

function renderCanvas() {
    const canvas = document.getElementById('skin-canvas');
    const ctx = canvas.getContext('2d');
    
    // Очищаем
    ctx.fillStyle = '#1a1a2e';
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    
    // Рисуем пиксели
    for (const [coord, data] of Object.entries(state.pixels)) {
        const [x, y] = coord.split(',').map(Number);
        ctx.fillStyle = data.color;
        ctx.fillRect(x, y, 1, 1);
    }
}

function getCanvasImageData() {
    const canvas = document.getElementById('skin-canvas');
    const ctx = canvas.getContext('2d');
    return ctx.getImageData(0, 0, canvas.width, canvas.height);
}

// ==================== 3D МОДЕЛЬ ====================
function init3D() {
    const container = document.getElementById('3d-container');
    const canvas = document.getElementById('3d-canvas');
    
    // Сцена
    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x1a1a2e);
    
    // Камера
    const camera = new THREE.PerspectiveCamera(
        50,
        container.clientWidth / container.clientHeight,
        0.1,
        1000
    );
    camera.position.z = 100;
    camera.position.y = 50;
    camera.lookAt(0, 0, 0);
    
    // Рендерер
    const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
    renderer.setSize(container.clientWidth, container.clientHeight);
    renderer.setPixelRatio(window.devicePixelRatio);
    
    // Освещение
    const ambientLight = new THREE.AmbientLight(0xffffff, 0.6);
    scene.add(ambientLight);
    
    const directionalLight = new THREE.DirectionalLight(0xffffff, 0.8);
    directionalLight.position.set(50, 100, 50);
    scene.add(directionalLight);
    
    // Создаём модель скина (упрощённая - просто плоскость)
    const skinGeometry = new THREE.BoxGeometry(32, 64, 16);
    
    // Создаём текстуру из canvas
    const canvas2d = document.getElementById('skin-canvas');
    const texture = new THREE.CanvasTexture(canvas2d);
    texture.magFilter = THREE.NearestFilter;
    texture.minFilter = THREE.NearestFilter;
    
    const skinMaterial = new THREE.MeshLambertMaterial({ 
        map: texture,
        transparent: true
    });
    
    const skinMesh = new THREE.Mesh(skinGeometry, skinMaterial);
    scene.add(skinMesh);
    
    state.threeScene = scene;
    state.threeRenderer = renderer;
    state.threeCamera = camera;
    state.skinMesh = skinMesh;
    
    // Анимация
    function animate() {
        requestAnimationFrame(animate);
        
        if (state.isAutoRotating) {
            skinMesh.rotation.y += 0.01;
        }
        
        renderer.render(scene, camera);
    }
    animate();
    
    // Ресайз
    window.addEventListener('resize', () => {
        const newWidth = container.clientWidth;
        const newHeight = container.clientHeight;
        
        camera.aspect = newWidth / newHeight;
        camera.updateProjectionMatrix();
        
        renderer.setSize(newWidth, newHeight);
    });
}

function updateSkinTexture() {
    if (!state.skinMesh) return;
    
    const canvas = document.getElementById('skin-canvas');
    const texture = state.skinMesh.material.map;
    texture.needsUpdate = true;
}

// ==================== API ====================
async function loadUser() {
    try {
        const response = await fetch(`${API_URL}/api/me`);
        if (response.ok) {
            state.user = await response.json();
            updateUserUI();
        }
    } catch (error) {
        console.log('Пользователь не авторизован');
    }
}

async function loadSkins() {
    try {
        const response = await fetch(`${API_URL}/api/skins`);
        if (response.ok) {
            const skins = await response.json();
            populateSkinSelect(skins);
            if (skins.length > 0) {
                loadSkinPixels(skins[0].id);
            }
        }
    } catch (error) {
        console.error('Ошибка загрузки скинов:', error);
    }
}

async function loadSkinPixels(skinId) {
    try {
        const response = await fetch(`${API_URL}/api/skins/${skinId}/pixels`);
        if (response.ok) {
            state.pixels = await response.json();
            renderCanvas();
            updateSkinTexture();
        }
    } catch (error) {
        console.error('Ошибка загрузки пикселей:', error);
    }
}

async function placePixel(x, y) {
    if (!state.user) {
        showNotification('Войдите чтобы ставить пиксели!', 'error');
        return;
    }
    
    try {
        const response = await fetch(`${API_URL}/api/skins/${state.currentSkinId}/pixels`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                x: x,
                y: y,
                color: state.selectedColor
            })
        });
        
        if (response.status === 429) {
            const data = await response.json();
            startCooldown(data.cooldown);
            showNotification(`Слишком часто! Подождите ${data.cooldown}с`, 'warning');
            return;
        }
        
        if (response.ok) {
            const pixel = await response.json();
            // Пиксель уже добавлен через WebSocket
        }
    } catch (error) {
        console.error('Ошибка установки пикселя:', error);
        showNotification('Ошибка при установке пикселя', 'error');
    }
}

// ==================== UI ====================
function initEventListeners() {
    // Логин/Логаут
    document.getElementById('login-btn').addEventListener('click', () => {
        window.location.href = `${API_URL}/auth/twitch`;
    });
    
    document.getElementById('logout-btn').addEventListener('click', async () => {
        await fetch(`${API_URL}/api/logout`, { method: 'POST' });
        state.user = null;
        updateUserUI();
        showNotification('Вы вышли из системы', 'info');
    });
    
    // Выбор цвета
    document.getElementById('color-input').addEventListener('input', (e) => {
        state.selectedColor = e.target.value;
    });
    
    // Пресеты цветов
    document.querySelectorAll('.color-preset').forEach(btn => {
        btn.addEventListener('click', () => {
            state.selectedColor = btn.dataset.color;
            document.getElementById('color-input').value = state.selectedColor;
        });
    });
    
    // Выбор скина
    document.getElementById('skin-select').addEventListener('change', (e) => {
        state.currentSkinId = parseInt(e.target.value);
        if (state.socket) {
            state.socket.emit('leave_skin', { skin_id: state.currentSkinId });
            state.socket.emit('join_skin', { skin_id: state.currentSkinId });
        }
        loadSkinPixels(state.currentSkinId);
    });
    
    // Скачивание
    document.getElementById('download-btn').addEventListener('click', () => {
        window.open(`${API_URL}/api/skins/${state.currentSkinId}/download`, '_blank');
    });
    
    // Вращение
    document.getElementById('rotate-btn').addEventListener('click', () => {
        if (state.skinMesh) {
            state.skinMesh.rotation.y += Math.PI / 4;
        }
    });
    
    // Авто-вращение
    document.getElementById('auto-rotate').addEventListener('change', (e) => {
        state.isAutoRotating = e.target.checked;
    });
}

function updateUserUI() {
    const userInfo = document.getElementById('user-info');
    const loginBtn = document.getElementById('login-btn');
    const logoutBtn = document.getElementById('logout-btn');
    
    if (state.user) {
        userInfo.classList.remove('hidden');
        loginBtn.classList.add('hidden');
        logoutBtn.classList.remove('hidden');
        
        document.getElementById('username').textContent = state.user.display_name || state.user.username;
        document.getElementById('user-avatar').src = state.user.avatar_url || '';
        
        const badge = document.getElementById('subscriber-badge');
        if (state.user.is_subscriber) {
            badge.classList.remove('hidden');
        } else {
            badge.classList.add('hidden');
        }
    } else {
        userInfo.classList.add('hidden');
        loginBtn.classList.remove('hidden');
        logoutBtn.classList.add('hidden');
    }
}

function populateSkinSelect(skins) {
    const select = document.getElementById('skin-select');
    select.innerHTML = skins.map(skin => 
        `<option value="${skin.id}">${skin.name}</option>`
    ).join('');
}

function addToHistory(pixelData) {
    state.history.unshift({
        ...pixelData,
        time: new Date()
    });
    
    // Ограничиваем историю
    if (state.history.length > 50) {
        state.history.pop();
    }
    
    renderHistory();
}

function renderHistory() {
    const container = document.getElementById('history-list');
    container.innerHTML = state.history.map(item => `
        <div class="history-item">
            <div class="history-color" style="background: ${item.color}"></div>
            <div class="history-info">
                <div class="history-coords">(${item.x}, ${item.y})</div>
                <div class="history-user">${item.username || 'Аноним'}</div>
            </div>
            <div class="history-time">${formatTime(item.time)}</div>
        </div>
    `).join('');
}

function formatTime(date) {
    return date.toLocaleTimeString('ru-RU', { 
        hour: '2-digit', 
        minute: '2-digit', 
        second: '2-digit' 
    });
}

function startCooldown(seconds) {
    state.cooldown = seconds;
    const overlay = document.getElementById('cooldown-overlay');
    const timer = document.getElementById('cooldown-timer');
    
    overlay.classList.remove('hidden');
    
    const interval = setInterval(() => {
        state.cooldown -= 0.1;
        timer.textContent = Math.max(0, state.cooldown).toFixed(1);
        
        if (state.cooldown <= 0) {
            clearInterval(interval);
            overlay.classList.add('hidden');
        }
    }, 100);
}

function showNotification(message, type = 'info') {
    const container = document.getElementById('notifications');
    const notification = document.createElement('div');
    notification.className = `notification ${type}`;
    notification.textContent = message;
    
    container.appendChild(notification);
    
    setTimeout(() => {
        notification.style.animation = 'slideIn 0.3s ease reverse';
        setTimeout(() => notification.remove(), 300);
    }, 3000);
}
