import streamlit as st
import requests
import os
import shutil
from typing import List
from pathlib import Path


API_BASE_URL = "http://localhost:8000/filter_faces"
UPLOAD_ROOT = "uploaded_images"
os.makedirs(UPLOAD_ROOT, exist_ok=True)



def post(endpoint: str, json=None, params=None):
    """Effectue une requête POST à l'API"""
    try:
        url = f"{API_BASE_URL}{endpoint}"
        r = requests.post(url, json=json, params=params)
        r.raise_for_status()
        return r.json()
    except requests.exceptions.RequestException as e:
        return {"error": str(e)}
    except Exception as e:
        return {"error": str(e)}


def save_uploaded_files(files, folder: str) -> List[str]:
    """Sauvegarde les fichiers uploadés et retourne leurs chemins"""
    base_path = os.path.join(UPLOAD_ROOT, folder)
    os.makedirs(base_path, exist_ok=True)

    paths = []
    for f in files:
        file_path = os.path.join(base_path, f.name)
        with open(file_path, "wb") as out:
            out.write(f.getbuffer())
        paths.append(file_path)
    return paths


def get_existing_folders() -> List[str]:
    """Récupère la liste des dossiers existants"""
    if not os.path.exists(UPLOAD_ROOT):
        return []
    
    folders = [
        d for d in os.listdir(UPLOAD_ROOT)
        if os.path.isdir(os.path.join(UPLOAD_ROOT, d)) and not d.startswith("_")
    ]
    return sorted(folders)


def get_folder_images(folder_name: str) -> List[str]:
    """Récupère les chemins des images d'un dossier"""
    folder_path = os.path.join(UPLOAD_ROOT, folder_name)
    if not os.path.exists(folder_path):
        return []
    
    images = [
        os.path.join(folder_path, f)
        for f in os.listdir(folder_path)
        if f.lower().endswith(("jpg", "jpeg", "png"))
    ]
    return sorted(images)



if "page" not in st.session_state:
    st.session_state.page = "dossiers"

if "consult_folder" not in st.session_state:
    st.session_state.consult_folder = None

if "upload_key" not in st.session_state:
    st.session_state.upload_key = 0



st.set_page_config(
    page_title="Filter Faces Manager",
    page_icon="📁",
    layout="wide",
    initial_sidebar_state="collapsed"
)


st.markdown("""
<style>
    .nav-button {
        padding: 0.5rem 2rem;
        margin: 0 0.5rem;
        border-radius: 8px;
        border: 2px solid #e0e0e0;
        background-color: white;
        cursor: pointer;
        transition: all 0.3s;
    }
    .nav-button:hover {
        border-color: #1f77b4;
        background-color: #f0f8ff;
    }
    .nav-button-active {
        border-color: #1f77b4;
        background-color: #1f77b4;
        color: white;
    }
    [data-testid="stSidebar"] {
        display: none;
    }
</style>
""", unsafe_allow_html=True)

col1, col2, col3 = st.columns([1, 1, 4])

with col1:
    if st.button("📁 Librairies", use_container_width=True, type="primary" if st.session_state.page == "dossiers" else "secondary"):
        st.session_state.page = "dossiers"
        st.session_state.consult_folder = None
        st.rerun()

with col2:
    if st.button("Filtrage", use_container_width=True, type="primary" if st.session_state.page == "filtrage" else "secondary"):
        st.session_state.page = "filtrage"
        st.rerun()

st.markdown("---")



if st.session_state.page == "dossiers":
    st.title("Gestion des dossiers images")
    
    
    st.markdown("### Créer ou alimenter un dossier")
    
    col1, col2 = st.columns([2, 3])
    
    with col1:
        folder_name = st.text_input(
            "Nom du dossier",
            placeholder="Ex: personnes_reference",
            help="Entrez le nom du dossier à créer ou alimenter"
        )
    
    with col2:
        uploaded_files = st.file_uploader(
            "Images à ajouter",
            accept_multiple_files=True,
            type=["jpg", "jpeg", "png"],
            key=f"uploaded_files_{st.session_state.upload_key}",
            help="Sélectionnez une ou plusieurs images"
        )
    
    if folder_name and uploaded_files:
        if st.button("Ajouter les images", type="primary"):
            # Barre de progression
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            
            status_text.text(f"Sauvegarde de {len(uploaded_files)} image(s)...")
            progress_bar.progress(25)
            
            image_paths = save_uploaded_files(uploaded_files, folder_name)
            
        
            status_text.text("Création du dossier...")
            progress_bar.progress(50)
            
            folder_path = os.path.join(UPLOAD_ROOT, folder_name)
            create_result = post("/create_folder", params={
                "folder_name": folder_name,
                "folder_path": folder_path
            })
            
           
            status_text.text("Ajout des images au dossier...")
            progress_bar.progress(75)
            
            payload = {
                "folder_name": folder_name,
                "images": image_paths
            }
            add_result = post("/add_images", json=payload)
            
         
            progress_bar.progress(100)
            status_text.empty()
            progress_bar.empty()
            
            if "error" in add_result:
                st.error(f"Erreur: {add_result['error']}")
            elif add_result.get("add_images") == "True":
                st.success(f"{len(image_paths)} image(s) ajoutée(s) au dossier '{folder_name}'")
               
                st.session_state.upload_key += 1
                st.rerun()
            else:
                st.warning("L'ajout des images a échoué")
    
    st.markdown("---")
    
    
    st.markdown("### Dossiers existants")
    
    folders = get_existing_folders()
    
    if not folders:
        st.info("Aucun dossier créé pour le moment. Commencez par en créer un ci-dessus.")
    else:
        st.caption(f"{len(folders)} dossier(s) disponible(s)")
        
        for folder in folders:
            with st.container(border=True):
                col1, col2, col3 = st.columns([4, 1, 1])
                
                with col1:
                    nb_images = len(get_folder_images(folder))
                    st.markdown(f"**📁 {folder}**")
                    st.caption(f"{nb_images} image(s)")
                
                with col2:
                    if st.button("Voir", key=f"view_{folder}", use_container_width=True):
                        st.session_state.consult_folder = folder
                        st.rerun()
                
                with col3:
                    if st.button("Supprimer", key=f"delete_{folder}", use_container_width=True):
                        # Appel à l'API pour supprimer le dossier
                        res = post("/delete_folder", params={"folder_name": folder})
                        
                        
                        folder_path = os.path.join(UPLOAD_ROOT, folder)
                        try:
                            if os.path.exists(folder_path):
                                shutil.rmtree(folder_path)
                            
                            if "error" in res:
                                st.warning(f"API: {res['error']} (dossier physique supprimé)")
                            elif res.get("delete_folder") == "True":
                                st.success(f"Dossier '{folder}' supprimé")
                            else:
                                st.info("Dossier physique supprimé")
                            
                            st.rerun()
                        except Exception as e:
                            st.error(f"Erreur lors de la suppression: {str(e)}")
        

        if st.session_state.consult_folder:
            st.markdown("---")
            folder = st.session_state.consult_folder
            st.markdown(f"### Contenu du dossier: **{folder}**")
            
            col_close, _ = st.columns([1, 5])
            with col_close:
                if st.button("Fermer", use_container_width=True):
                    st.session_state.consult_folder = None
                    st.rerun()
            
            images = get_folder_images(folder)
            
            if images:
                st.caption(f"{len(images)} image(s)")
                

                cols = st.columns(5)
                for idx, img in enumerate(images):
                    with cols[idx % 5]:
                        st.image(img, caption=os.path.basename(img), use_container_width=True)
                        if st.button("Supprimer", key=f"del_img_{idx}_{img}", use_container_width=True):
                            # Appel API pour supprimer l'image
                            payload = {
                                "folder_name": folder,
                                "images": [img]
                            }
                            res = post("/remove_images", json=payload)
                            
                            # Suppression physique de l'image
                            try:
                                if os.path.exists(img):
                                    os.remove(img)
                                st.success(f"Image supprimée")
                                st.rerun()
                            except Exception as e:
                                st.error(f"Erreur: {str(e)}")
            else:
                st.info("Aucune image dans ce dossier")

# ============================
# PAGE 2: Filtrage
# ============================

elif st.session_state.page == "filtrage":
    st.title("Filtrage des images")
    st.markdown("Filtrez un dossier d'images en utilisant des images de référence")
    
    folders = get_existing_folders()
    
    if not folders:
        st.warning("Aucun dossier image disponible. Créez-en un d'abord dans la page 'Librairies'.")
        st.stop()
    
    # --- Sélection du dossier ---
    st.markdown("### 1. Choisir le dossier à filtrer")
    
    col1, col2 = st.columns([2, 3])
    
    with col1:
        selected_folder = st.selectbox(
            "Dossier source",
            options=folders,
            help="Sélectionnez le dossier contenant les images à filtrer"
        )
    
    with col2:
        nb_images = len(get_folder_images(selected_folder))
        st.metric("Images dans le dossier", nb_images)
    
    st.markdown("---")
    
    # --- Mode de filtrage ---
    st.markdown("### 2. Choisir le mode de filtrage")
    
  
    
    mode = st.radio(
        "Mode",
        options=["intersection", "union"],
        format_func=lambda x: "Intersection" if x == "intersection" else "Union",
        horizontal=True,
    )
    
    st.markdown("---")
    
    # --- Upload des références ---
    st.markdown("### 3. Uploader les images de référence")
    
    uploaded_refs = st.file_uploader(
        "Images de référence",
        accept_multiple_files=True,
        type=["jpg", "jpeg", "png"],
        help="Sélectionnez les images contenant les personnes à rechercher",
        key="ref_uploader"
    )
    
    if uploaded_refs:
        st.success(f"{len(uploaded_refs)} image(s) de référence chargée(s)")
        
        # Aperçu des références
        with st.expander("Aperçu des images de référence"):
            cols = st.columns(5)
            for idx, ref in enumerate(uploaded_refs):
                with cols[idx % 5]:
                    st.image(ref, caption=ref.name, use_container_width=True)
        
        st.markdown("---")
        
        # --- Lancement du filtrage ---
        st.markdown("### 4. Lancer le filtrage")
        
        if st.button("Filtrer les images", type="primary", use_container_width=False):
            # Barre de progression
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            # Étape 1: Sauvegarde des références
            status_text.text("Sauvegarde des images de référence...")
            progress_bar.progress(20)
            ref_paths = save_uploaded_files(uploaded_refs, "_refs")
            
            # Étape 2: Préparation du filtrage
            status_text.text("Préparation du filtrage...")
            progress_bar.progress(40)
            payload = {
                "folder_name": selected_folder,
                "images": ref_paths
            }
            
            # Étape 3: Filtrage
            status_text.text("Filtrage en cours...")
            progress_bar.progress(60)
            endpoint = "/filter_intersection" if mode == "intersection" else "/filter_union"
            result = post(endpoint, json=payload)
            
            # Étape 4: Finalisation
            progress_bar.progress(100)
            status_text.empty()
            progress_bar.empty()
            
            # Afficher les résultats
            st.markdown("---")
            st.markdown("### Résultats du filtrage")
            
            if "error" in result:
                st.error(f"Erreur lors du filtrage: {result['error']}")
            elif "Filter folder" in result:
                filtered_images = result["Filter folder"]
                
                if isinstance(filtered_images, list) and filtered_images:
                    st.success(f"{len(filtered_images)} image(s) correspondante(s) trouvée(s)")
                    
                    # Affichage des résultats
                    cols = st.columns(4)
                    for idx, img_path in enumerate(filtered_images):
                        with cols[idx % 4]:
                            if os.path.exists(img_path):
                                st.image(img_path, caption=os.path.basename(img_path), use_container_width=True)
                            else:
                                st.warning(f"Image introuvable: {os.path.basename(img_path)}")
                else:
                    st.warning("Aucune image ne correspond aux critères de filtrage")
            else:
                st.json(result)

# ============================
# Footer
# ============================

st.markdown("---")
st.caption("Filter Faces Manager – Interface Streamlit pour la gestion et le filtrage d'images")