import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
from datetime import datetime
from PIL import Image

# Настройка страницы (Широкий режим для двух независимых окон)
st.set_page_config(page_title="Нейровольт — Сибур-Кстово", page_icon="⚡", layout="wide")

# Инициализация базы данных в оперативной памяти
if "engines" not in st.session_state:
    st.session_state.engines = {}
if "chat_history" not in st.session_state:
    st.session_state.chat_history = [{"role": "assistant", "text": "Система Нейровольт готова к загрузке техкарт и исторических данных."}]
if "current_mode" not in st.session_state:
    st.session_state.current_mode = "IDLE" 
if "active_load_engine" not in st.session_state:
    st.session_state.active_load_engine = None
if "active_repair_engine" not in st.session_state:
    st.session_state.active_repair_engine = None
if "repair_step_idx" not in st.session_state:
    st.session_state.repair_step_idx = 0

def add_chat_message(role, text, image=None):
    st.session_state.chat_history.append({"role": role, "text": text, "image": image})

# Разделение экрана на два независимых окна: Чат (лево) и Цифровой Паспорт (право)
col_chat, col_passport = st.columns([1.5, 1])

# ==========================================
# ЛЕВОЕ ОКНО: ОСНОВНОЙ ЧАТ И ПОШАГОВЫЙ РЕМОНТ
# ==========================================
with col_chat:
    st.title("⚡ Терминал ТОиР «Нейровольт»")
    st.markdown("---")
    
    # Окно ручной загрузки этапов (появляется только при команде "Загружаю данные...")
    if st.session_state.current_mode == "LOADING":
        engine = st.session_state.active_load_engine
        st.info(f"**ЭТАП 1: ЗАГРУЗКА И ОБУЧЕНИЕ**\n\nЗагрузка техкарты для: **{engine}**")
        
        c1, c2 = st.columns(2)
        with c1:
            step_name = st.text_input("Название этапа (например: '1 ЭТАП. Вскрытие БРНО')", key="load_name")
            step_text = st.text_area("Описание работ и замеров", key="load_text")
        with c2:
            step_img = st.file_uploader("Прикрепить фото к этапу", type=["png", "jpg", "jpeg"], key="load_img")
        
        col_btn1, col_btn2 = st.columns(2)
        with col_btn1:
            if st.button("➕ Сохранить этап в базу"):
                if step_name and step_text:
                    img_obj = Image.open(step_img) if step_img else None
                    st.session_state.engines[engine]["steps"].append({
                        "name": step_name, "text": step_text, "image": img_obj
                    })
                    st.success(f"Шаг '{step_name}' успешно сохранен!")
                else:
                    st.error("Введите название и описание этапа.")
        with col_btn2:
            if st.button("✅ Завершить загрузку техкарты"):
                st.session_state.current_mode = "IDLE"
                add_chat_message("assistant", f"Данные по {engine} успешно внесены в систему Нейровольт. Жду агрегат в ремонт.")
                st.session_state.active_load_engine = None
                st.rerun()
        st.markdown("---")

    # Контейнер для отображения истории переписки
    chat_container = st.container(height=500)
    with chat_container:
        for msg in st.session_state.chat_history:
            with st.chat_message(msg["role"]):
                st.write(msg["text"])
                if msg.get("image"):
                    st.image(msg["image"], width=400)

    # Строка ввода для общения с ИИ
    user_input = st.chat_input("Введите команду (например: 'Градирня-1 приехал в ремонт')")
    
    if user_input:
        add_chat_message("user", user_input)
        cmd = user_input.strip().lower()

        # Триггер: ЗАГРУЗКА
        if "загружаю данные по электродвигателю" in cmd:
            raw_name = user_input.replace("Загружаю данные по электродвигателю", "").replace("загружаю данные по электродвигателю", "").strip()
            if raw_name:
                st.session_state.active_load_engine = raw_name
                st.session_state.current_mode = "LOADING"
                # Создаем пустую запись в БД, если ее нет
                if raw_name not in st.session_state.engines:
                    st.session_state.engines[raw_name] = {"steps": [], "history": []}
                add_chat_message("assistant", f"Режим обучения активирован. Введите этапы для {raw_name} в форме выше.")
                st.rerun()

        # Триггер: СТАРТ РЕМОНТА
        elif "приехал в ремонт" in cmd:
            raw_name = user_input.replace("приехал в ремонт", "").replace("Приехал в ремонт", "").strip()
            if raw_name in st.session_state.engines and len(st.session_state.engines[raw_name]["steps"]) > 0:
                st.session_state.active_repair_engine = raw_name
                st.session_state.current_mode = "REPAIR"
                st.session_state.repair_step_idx = 0
                
                # Выдача ПЕРВОГО пункта
                first_step = st.session_state.engines[raw_name]["steps"][0]
                welcome_msg = f"Привет! Это электродвигатель {raw_name}. Начинаем ремонт.\n\n**{first_step['name']}**: {first_step['text']}"
                add_chat_message("assistant", welcome_msg, image=first_step["image"])
                st.rerun()
            else:
                add_chat_message("assistant", f"Ошибка: Техкарта для '{raw_name}' не найдена или пуста. Загрузите данные.")
                st.rerun()

        # Триггер: СЛЕДУЮЩИЙ ШАГ
        elif cmd in ["далее", "выполнено"] and st.session_state.current_mode == "REPAIR":
            engine = st.session_state.active_repair_engine
            steps = st.session_state.engines[engine]["steps"]
            next_idx = st.session_state.repair_step_idx + 1
            
            if next_idx < len(steps):
                st.session_state.repair_step_idx = next_idx
                current_step = steps[next_idx]
                msg = f"**{current_step['name']}**: {current_step['text']}"
                
                # Подсказка на последнем шаге
                if next_idx == len(steps) - 1:
                    msg += "\n\n*(Внесите финальные замеры в окно «Цифровой паспорт» справа)*"
                    
                add_chat_message("assistant", msg, image=current_step["image"])
                st.rerun()
            else:
                st.session_state.current_mode = "IDLE"
                st.session_state.active_repair_engine = None
                add_chat_message("assistant", "Все этапы ремонта выполнены. Внесите замеры в правое окно для построения графика.")
                st.rerun()
        else:
            if st.session_state.current_mode == "REPAIR":
                add_chat_message("assistant", "Ожидаю команду «Выполнено» или «Далее» для перехода к следующему пункту, либо данные замеров.")
            st.rerun()


# ==========================================
# ПРАВОЕ ОКНО: ОТДЕЛЬНОЕ ОКНО "ЦИФРОВОЙ ПАСПОРТ" (Всегда активно)
# ==========================================
with col_passport:
    st.markdown("### 📊 ЦИФРОВОЙ ПАСПОРТ И ВЕРДИКТ")
    st.info("Это окно работает всегда и ждет данные по двигателям для сохранения истории и построения графиков деградации.")
    
    # Селектор двигателя для аналитики
    engine_list = list(st.session_state.engines.keys())
    if not engine_list:
        st.warning("База данных пуста. Загрузите оборудование через чат.")
    else:
        # Автоматически выбираем тот, что в ремонте, либо даем выбрать вручную
        default_idx = engine_list.index(st.session_state.active_repair_engine) if st.session_state.active_repair_engine in engine_list else 0
        selected_engine = st.selectbox("Выбрать электродвигатель для ввода данных:", engine_list, index=default_idx)
        
        st.markdown("**Внести исторические или новые замеры:**")
        col_d1, col_d2 = st.columns(2)
        with col_d1:
            m_date = st.date_input("Дата замера", format="DD.MM.YYYY")
            m_iso = st.number_input("Изоляция (МОм)", min_value=0.0, value=10.0, step=0.1)
        with col_d2:
            m_vib = st.number_input("Вибрация (мм/с)", min_value=0.0, value=2.0, step=0.1)
            m_cur = st.number_input("Ток (А)", min_value=0.0, value=40.0, step=1.0)
            
        if st.button("💾 Сохранить данные и обновить график", type="primary", use_container_width=True):
            date_str = m_date.strftime("%d.%m.%Y")
            st.session_state.engines[selected_engine]["history"].append({
                "date": date_str, "isolation": m_iso, "vibration": m_vib, "current": m_cur
            })
            st.success("Данные сохранены!")

        # Построение графика и выдача вердикта, если есть данные
        history = st.session_state.engines[selected_engine]["history"]
        if len(history) > 0:
            st.markdown("---")
            df = pd.DataFrame(history)
            
            # Matplotlib график
            fig, ax1 = plt.subplots(figsize=(5, 3))
            fig.patch.set_facecolor('#0e1117')
            ax1.set_facecolor('#1e222b')
            
            ax1.plot(df['date'], df['vibration'], color='#ff4b4b', marker='o', label='Вибрация (мм/с)')
            ax1.set_ylabel('Вибрация', color='#ff4b4b')
            ax1.tick_params(axis='y', labelcolor='#ff4b4b')
            ax1.tick_params(axis='x', colors='white', rotation=45)
            
            ax2 = ax1.twinx()
            ax2.plot(df['date'], df['isolation'], color='#00f0ff', marker='s', linestyle='--', label='Изоляция (МОм)')
            ax2.set_ylabel('Изоляция', color='#00f0ff')
            ax2.tick_params(axis='y', labelcolor='#00f0ff')
            
            plt.title(f"Тренд: {selected_engine}", color='white', fontsize=10)
            st.pyplot(fig)
            
            # Генерация Вердикта на основе последнего замера
            latest = history[-1]
            first = history[0]
            
            trend_text = f"Вибрация изменилась с {first['vibration']} до {latest['vibration']} мм/с, изоляция изменилась с {first['isolation']} МОм до {latest['isolation']} МОм."
            
            # Логика принятия решения
            if latest['vibration'] > 4.5 or latest['isolation'] < 1.0:
                verdict = "Внимание! Динамика отрицательная. Риск отказа высокий. Требуется превентивная перемотка статора, иначе двигатель сгорит (потенциальный ущерб 4 млн руб.)"
                st.error(f"**ВЕРДИКТ:**\n{trend_text}\n\n{verdict}")
            else:
                verdict = "Оборудование в норме, ресурс восстановлен."
                st.success(f"**ВЕРДИКТ:**\n{trend_text}\n\n{verdict}")