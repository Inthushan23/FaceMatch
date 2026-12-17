import streamlit as st
import requests
import os
import shutil
from typing import List

from facematch.config import BACKEND_URL
from facematch.ui.config import UPLOAD_ROOT


os.makedirs(UPLOAD_ROOT, exist_ok=True)


def post(endpoint: str, json=None, params=None):
    """Send a POST request to the API."""
    try:
        url = f"{BACKEND_URL}/filter_faces{endpoint}"
        r = requests.post(url, json=json, params=params)
        r.raise_for_status()
        return r.json()
    except requests.exceptions.RequestException as e:
        return {"error": str(e)}
    except Exception as e:
        return {"error": str(e)}


def save_uploaded_files(files, folder: str) -> List[str]:
    """Save uploaded files and return their paths."""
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
    """Get the list of existing folders."""
    if not os.path.exists(UPLOAD_ROOT):
        return []

    folders = [
        d
        for d in os.listdir(UPLOAD_ROOT)
        if os.path.isdir(os.path.join(UPLOAD_ROOT, d)) and not d.startswith("_")
    ]
    return sorted(folders)


def get_folder_images(folder_name: str) -> List[str]:
    """Get the image paths for a folder."""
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
    initial_sidebar_state="collapsed",
)


st.markdown(
    """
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
""",
    unsafe_allow_html=True,
)

col1, col2, col3 = st.columns([1, 1, 4])

with col1:
    if st.button(
        "📁 Libraries",
        width="stretch",
        type="primary" if st.session_state.page == "dossiers" else "secondary",
    ):
        st.session_state.page = "dossiers"
        st.session_state.consult_folder = None
        st.rerun()

with col2:
    if st.button(
        "Filtering",
        width="stretch",
        type="primary" if st.session_state.page == "filtrage" else "secondary",
    ):
        st.session_state.page = "filtrage"
        st.rerun()

st.markdown("---")


if st.session_state.page == "dossiers":
    st.title("Image Folder Management")

    st.markdown("### Create or add to a folder")

    col1, col2 = st.columns([2, 3])

    with col1:
        folder_name = st.text_input(
            "Folder name",
            placeholder="Example: reference_people",
            help="Enter the name of the folder to create or add to",
        )

    with col2:
        uploaded_files = st.file_uploader(
            "Images to add",
            accept_multiple_files=True,
            type=["jpg", "jpeg", "png"],
            key=f"uploaded_files_{st.session_state.upload_key}",
            help="Select one or more images",
        )

    if folder_name and uploaded_files:
        if st.button("Add images", type="primary"):
            # Progress bar
            progress_bar = st.progress(0)
            status_text = st.empty()

            status_text.text(f"Saving {len(uploaded_files)} image(s)...")
            progress_bar.progress(25)

            image_paths = save_uploaded_files(uploaded_files, folder_name)

            status_text.text("Creating folder...")
            progress_bar.progress(50)

            folder_path = os.path.join(UPLOAD_ROOT, folder_name)
            create_result = post(
                "/create_folder",
                params={"folder_name": folder_name, "folder_path": folder_path},
            )

            status_text.text("Adding images to folder...")
            progress_bar.progress(75)

            payload = {"folder_name": folder_name, "images": image_paths}
            add_result = post("/add_images", json=payload)

            progress_bar.progress(100)
            status_text.empty()
            progress_bar.empty()

            if "error" in add_result:
                st.error(f"Error: {add_result['error']}")
            elif add_result.get("add_images") == "True":
                st.success(
                    f"{len(image_paths)} image(s) added to folder '{folder_name}'"
                )

                st.session_state.upload_key += 1
                st.rerun()
            else:
                st.warning("Failed to add images")

    st.markdown("---")

    st.markdown("### Existing folders")

    folders = get_existing_folders()

    if not folders:
        st.info("No folders have been created yet. Start by creating one above.")
    else:
        st.caption(f"{len(folders)} folder(s) available")

        for folder in folders:
            with st.container(border=True):
                col1, col2, col3 = st.columns([4, 1, 1])

                with col1:
                    nb_images = len(get_folder_images(folder))
                    st.markdown(f"**📁 {folder}**")
                    st.caption(f"{nb_images} image(s)")

                with col2:
                    if st.button("View", key=f"view_{folder}", width="stretch"):
                        st.session_state.consult_folder = folder
                        st.rerun()

                with col3:
                    if st.button("Delete", key=f"delete_{folder}", width="stretch"):
                        # Call the API to delete the folder
                        res = post("/delete_folder", params={"folder_name": folder})

                        folder_path = os.path.join(UPLOAD_ROOT, folder)
                        try:
                            if os.path.exists(folder_path):
                                shutil.rmtree(folder_path)

                            if "error" in res:
                                st.warning(
                                    f"API: {res['error']} (physical folder deleted)"
                                )
                            elif res.get("delete_folder") == "True":
                                st.success(f"Folder '{folder}' deleted")
                            else:
                                st.info("Physical folder deleted")

                            st.rerun()
                        except Exception as e:
                            st.error(f"Error during deletion: {str(e)}")

        if st.session_state.consult_folder:
            st.markdown("---")
            folder = st.session_state.consult_folder
            st.markdown(f"### Folder contents: **{folder}**")

            col_close, _ = st.columns([1, 5])
            with col_close:
                if st.button("Close", width="stretch"):
                    st.session_state.consult_folder = None
                    st.rerun()

            images = get_folder_images(folder)

            if images:
                st.caption(f"{len(images)} image(s)")

                cols = st.columns(5)
                for idx, img in enumerate(images):
                    with cols[idx % 5]:
                        st.image(img, caption=os.path.basename(img), width="stretch")
                        if st.button(
                            "Delete",
                            key=f"del_img_{idx}_{img}",
                            width="stretch",
                        ):
                            # Call the API to delete the image
                            payload = {"folder_name": folder, "images": [img]}
                            res = post("/remove_images", json=payload)

                            # Delete the image physically
                            try:
                                if os.path.exists(img):
                                    os.remove(img)
                                st.success("Image deleted")
                                st.rerun()
                            except Exception as e:
                                st.error(f"Error: {str(e)}")
            else:
                st.info("No images in this folder")


elif st.session_state.page == "filtrage":
    st.title("Image Filtering")
    st.markdown("Filter an image folder using reference images")

    folders = get_existing_folders()

    if not folders:
        st.warning(
            "No image folders are available. Create one first in the 'Libraries' page."
        )
        st.stop()

    # --- Folder selection ---
    st.markdown("### 1. Choose the folder to filter")

    col1, col2 = st.columns([2, 3])

    with col1:
        selected_folder = st.selectbox(
            "Source folder",
            options=folders,
            help="Select the folder containing the images to filter",
        )

    with col2:
        nb_images = len(get_folder_images(selected_folder))
        st.metric("Images in folder", nb_images)

    st.markdown("---")

    # --- Mode de filtrage ---
    st.markdown("### 2. Choose the filtering mode")

    mode = st.radio(
        "Mode",
        options=["intersection", "union"],
        format_func=lambda x: "Intersection" if x == "intersection" else "Union",
        horizontal=True,
    )

    st.markdown("---")

    # --- Reference upload ---
    st.markdown("### 3. Upload reference images")

    uploaded_refs = st.file_uploader(
        "Reference images",
        accept_multiple_files=True,
        type=["jpg", "jpeg", "png"],
        help="Select images containing the people to search for",
        key="ref_uploader",
    )

    if uploaded_refs:
        st.success(f"{len(uploaded_refs)} reference image(s) loaded")

        # Reference preview
        with st.expander("Reference image preview"):
            cols = st.columns(5)
            for idx, ref in enumerate(uploaded_refs):
                with cols[idx % 5]:
                    st.image(ref, caption=ref.name, width="stretch")

        st.markdown("---")

        # --- Lancement du filtrage ---
        st.markdown("### 4. Start filtering")

        if st.button("Filter images", type="primary", width="content"):
            # Progress bar
            progress_bar = st.progress(0)
            status_text = st.empty()

            # Step 1: Save references
            status_text.text("Saving reference images...")
            progress_bar.progress(20)
            ref_paths = save_uploaded_files(uploaded_refs, "_refs")

            # Step 2: Prepare filtering
            status_text.text("Preparing filtering...")
            progress_bar.progress(40)
            payload = {"folder_name": selected_folder, "images": ref_paths}

            # Step 3: Filtering
            status_text.text("Filtering...")
            progress_bar.progress(60)
            endpoint = (
                "/filter_intersection" if mode == "intersection" else "/filter_union"
            )
            result = post(endpoint, json=payload)

            # Step 4: Finalization
            progress_bar.progress(100)
            status_text.empty()
            progress_bar.empty()

            # Show results
            st.markdown("---")
            st.markdown("### Filtering results")

            if "error" in result:
                st.error(f"Filtering error: {result['error']}")
            elif "Filter folder" in result:
                filtered_images = result["Filter folder"]

                if isinstance(filtered_images, list) and filtered_images:
                    st.success(f"{len(filtered_images)} matching image(s) found")

                    # Show results
                    cols = st.columns(4)
                    for idx, img_path in enumerate(filtered_images):
                        with cols[idx % 4]:
                            if os.path.exists(img_path):
                                st.image(
                                    img_path,
                                    caption=os.path.basename(img_path),
                                    width="stretch",
                                )
                            else:
                                st.warning(
                                    f"Image not found: {os.path.basename(img_path)}"
                                )
                else:
                    st.warning("No images match the filtering criteria")
            else:
                st.json(result)


st.markdown("---")
st.caption(
    "Filter Faces Manager – Streamlit interface for image management and filtering"
)
