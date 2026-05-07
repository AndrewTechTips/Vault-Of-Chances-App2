import streamlit as st
import pandas as pd
from streamlit_gsheets import GSheetsConnection
import time
import re

st.set_page_config(page_title="Predare Proiect Statistică", layout="centered")

# URL-ul este același, deoarece folosim aceeași bază de date
URL_TABEL = "https://docs.google.com/spreadsheets/d/1iW5EzJv7lEgf-E5Lfq6pW6X8tY7JCuaCPLwq2sDCHfk/edit"

conn = st.connection("gsheets", type=GSheetsConnection)


def citeste_sheet():
    df = conn.read(spreadsheet=URL_TABEL, worksheet="Date_Studenti", ttl=0).astype(str)
    df = df.replace("nan", "")
    return df


def update_sheet(new_df):
    conn.update(spreadsheet=URL_TABEL, worksheet="Date_Studenti", data=new_df)
    st.cache_data.clear()


# --- INTERFAȚA ---
st.header("Rezolvările temelor pentru examenul de Teoria Probabilităților")
st.info(
    "Caută-ți numele în lista de mai jos. Câmpurile pentru link-uri se vor adapta automat în funcție de câte probleme ai ales.")

df = citeste_sheet()

# Construim lista de studenți care au rezervat dar NU au pus încă link-ul 1
studenti_dict = {}
for idx, row in df.iterrows():
    email_extras = str(row['Email']).strip()
    link_existent = str(row['Link_Video_1']).strip()

    # Adăugăm în listă DOAR dacă există rezervare dar nu există link video încă
    if email_extras and link_existent in ["", "nan", "None"]:
        nume_complet = f"{row['Numele']} {row['Prenumele']}"
        if nume_complet in studenti_dict:
            nume_complet += f" (Grupa {row['Grupa']})"
        studenti_dict[nume_complet] = email_extras

if not studenti_dict:
    st.success("🎉 Toți studenții înscriși și-au încărcat deja rezolvările sau nu există încă rezervări.")
else:
    lista_studenti_afisata = ["Selectează..."] + sorted(studenti_dict.keys())
    student_selectat = st.selectbox("Caută-ți numele în listă:", lista_studenti_afisata)

    if student_selectat != "Selectează...":
        email_extras = studenti_dict[student_selectat]
        idx_student = df[df['Email'] == email_extras].index[0]

        # Extragem numerele exercițiilor (curatate de .0)
        p1_asignat = int(float(str(df.at[idx_student, 'Problema_1'])))
        p2_brut = str(df.at[idx_student, 'Problema_2']).strip()
        are_doua_probleme = p2_brut not in ["Neales", "", "nan", "None"]
        p2_asignat = int(float(p2_brut)) if are_doua_probleme else "Neales"

        st.write("---")
        st.info("Confirmă datele tale:")
        col1, col2 = st.columns(2)
        with col1:
            st.text_input("Email", value=df.at[idx_student, 'Email'], disabled=True)
        with col2:
            st.text_input("Telefon", value=df.at[idx_student, 'Telefon'], disabled=True)

        msg_probleme = f"**{p1_asignat}**" if not are_doua_probleme else f"**{p1_asignat}** și **{p2_asignat}**"
        st.write(f"👉 Predai rezolvarea pentru: {msg_probleme}")

        with st.form("form_video", clear_on_submit=False):
            st.write("Introdu link-urile YouTube:")
            link_v1 = st.text_input(f"Link video exercițiul {p1_asignat}", key="f2_v1")

            link_v2 = ""
            if are_doua_probleme:
                link_v2 = st.text_input(f"Link video exercițiul {p2_asignat}", key="f2_v2")

            submit_video = st.form_submit_button("Trimite Rezolvările")

            if submit_video:
                if not link_v1:
                    st.error(f"Link-ul pentru problema {p1_asignat} este obligatoriu!")
                elif are_doua_probleme and not link_v2:
                    st.error(f"Ai rezervat 2 probleme. Link-ul pentru problema {p2_asignat} este obligatoriu!")
                else:
                    df_upd = citeste_sheet()
                    idx_upd = df_upd[df_upd['Email'] == email_extras].index[0]

                    df_upd.at[idx_upd, 'Link_Video_1'] = link_v1.strip()
                    if are_doua_probleme:
                        df_upd.at[idx_upd, 'Link_Video_2'] = link_v2.strip()

                    update_sheet(df_upd)
                    st.success("✅ Rezolvările au fost salvate cu succes!")

                    # Ștergem link-urile din memorie pentru a goli formularul
                    if 'f2_v1' in st.session_state: del st.session_state['f2_v1']
                    if 'f2_v2' in st.session_state: del st.session_state['f2_v2']

                    time.sleep(3)
                    st.rerun()