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

function getCookie(name) {
    const value = `; ${document.cookie}`;
    const parts = value.split(`; ${name}=`);
    if (parts.length === 2) return parts.pop().split(';').shift();
}

const token = getCookie('token');

if (token) {
    const decoded = parseJwt(token);
    const userId = decoded.id;
    
    console.log('Текущий user_id:', userId);
    
    fetch(`/A01/get-notes?user_id=${userId}`)
        .then(response => response.json())
        .then(data => {
            const container = document.getElementById('notes-container');
            const notes = Array.isArray(data) ? data : (data.notes || data.data || []);
            
            if (notes && notes.length > 0) {
                let html = '';
                notes.forEach(note => {
                    html += `
                        <div class="note">
                            <p><strong>${note.note_header || 'Без заголовка'}</strong></p>
                            <p>${note.text_of_note || ''}</p>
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