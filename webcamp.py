import io
from datetime import datetime

import streamlit as st
from PIL import Image

st.set_page_config(page_title="Webcam App", page_icon="📷")
st.title("📷 Webcam App")
st.write("Camera allow karein, phir **Take Photo** button dabayein.")

photo = st.camera_input("Camera")

if photo is not None:
    image = Image.open(photo)
    st.subheader("Aap ki picture")
    st.image(image)

    buffer = io.BytesIO()
    image.convert("RGB").save(buffer, format="JPEG")

    st.download_button(
        label="Picture download karein",
        data=buffer.getvalue(),
        file_name=f"photo_{datetime.now():%Y%m%d_%H%M%S}.jpg",
        mime="image/jpeg",
    )