function parseJwt(token) {
    try {
        const base64Url = token.split('.')[1];
        const base64 = base64Url.replace(/-/g, '+').replace(/_/g, '/');
        const jsonPayload = decodeURIComponent(atob(base64).split('').map(function(c) {
        return '%' + ('00' + c.charCodeAt(0).toString(16)).slice(-2);
        }).join(''));
        return JSON.parse(jsonPayload);
    } catch (error) {
        console.error('Ошибка декодирования токена:', error);
        return null;
    }
}

// Получаем токен из куки
function getCookie(name) {
    const value = `; ${document.cookie}`;
    const parts = value.split(`; ${name}=`);
    if (parts.length === 2) return parts.pop().split(';').shift();
}

// Получаем токен
const token = getCookie('token'); // Или как называется ваша кука

if (token) {
    // Декодируем токен
    const decoded = parseJwt(token);
    const userId = decoded.id; // Берем id из токена
    
    console.log('Текущий user_id:', userId);
    
    // Отправляем запрос с текущим user_id
    fetch(`http://localhost:5000/get-notes?user_id=${userId}`)
        .then(response => response.json())
        .then(data => {
const container = document.getElementById('notes-container');
const notes = data.notes || data.data || (Array.isArray(data) ? data : []);

if (notes && notes.length > 0) {
    let html = '';
    notes.forEach(note => {
        html += `
<div class="note">
    <p><strong>${note.note_header || note.title || 'Без заголовка'}</strong></p>
    <p>${note.text_of_note || note.content || ''}</p>
</div>
        `;
    });
    container.innerHTML = html;
} else {
    container.innerHTML = `
        <div class="note">
<p>У вас пока нет заметок</p>
<small>Создайте первую заметку выше</small>
        </div>
    `;
}
        })
        .catch(error => {
console.error('Ошибка:', error);
document.getElementById('notes-container').innerHTML = `
    <div class="note">
        <p style="color: red;">Ошибка загрузки заметок</p>
        <small>${error.message}</small>
    </div>
`;
        });
} else {
    console.error('Токен не найден');
    document.getElementById('notes-container').innerHTML = `
        <div class="note">
<p style="color: red;">Пользователь не авторизован</p>
        </div>
    `;
}