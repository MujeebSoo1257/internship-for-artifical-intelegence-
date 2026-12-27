import threading
import time

import av
import cv2
import numpy as np
import streamlit as st
from deepface import DeepFace
from streamlit_webrtc import VideoProcessorBase, WebRtcMode, webrtc_streamer

st.set_page_config(page_title="AI Live Mood Detection", page_icon="😊", layout="wide")

# Colors are in BGR (OpenCV order)
MOODS = {
    "happy": ("Happy / Khush", (0, 200, 0)),
    "angry": ("Angry / Ghussa", (0, 0, 255)),
    "sad": ("Sad / Udaas", (255, 0, 0)),
    "neutral": ("Neutral / Normal", (200, 200, 200)),
    "surprise": ("Surprise / Hairan", (0, 200, 255)),
    "fear": ("Fear / Dara Hua", (200, 0, 200)),
    "disgust": ("Disgust / Napasand", (0, 100, 100)),
}


def analyze(img):
    result = DeepFace.analyze(
        img, actions=["emotion"], enforce_detection=False,
        detector_backend="opencv", silent=True,
    )
    return result[0] if isinstance(result, list) else result


@st.cache_resource(show_spinner="AI model load ho raha hai...")
def warmup():
    analyze(np.zeros((224, 224, 3), dtype=np.uint8))
    return True


warmup()


class MoodProcessor(VideoProcessorBase):
    def __init__(self):
        self.lock = threading.Lock()
        self.mood = "neutral"
        self.scores = {}
        self.error = None
        self.busy = False
        self.last_run = 0.0

    def _detect(self, img):
        # Runs in the background so the video never freezes
        try:
            result = analyze(img)
            with self.lock:
                self.mood = result["dominant_emotion"]
                self.scores = {k: float(v) for k, v in result["emotion"].items()}
                self.error = None
        except Exception as e:
            with self.lock:
                self.error = str(e)
        finally:
            self.busy = False

    def recv(self, frame: av.VideoFrame) -> av.VideoFrame:
        img = frame.to_ndarray(format="bgr24")

        if not self.busy and time.time() - self.last_run >= 0.7:
            self.busy = True
            self.last_run = time.time()
            h, w = img.shape[:2]
            small = cv2.resize(img, (320, int(320 * h / w)))
            threading.Thread(target=self._detect, args=(small,), daemon=True).start()

        with self.lock:
            mood = self.mood
            conf = self.scores.get(mood, 0.0)

        label, color = MOODS[mood]
        cv2.putText(img, f"{label}  {conf:.0f}%", (10, 35),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, color, 2, cv2.LINE_AA)
        return av.VideoFrame.from_ndarray(img, format="bgr24")


st.title("😊 AI Live Mood Detection")
st.caption("Real-time facial emotion detection using DeepFace + WebRTC")

col1, col2 = st.columns([2, 1])

with col1:
    ctx = webrtc_streamer(
        key="mood",
        mode=WebRtcMode.SENDRECV,
        video_processor_factory=MoodProcessor,
        media_stream_constraints={
            "video": {"width": 640, "height": 480, "frameRate": 15},
            "audio": False,
        },
        async_processing=True,
        rtc_configuration={"iceServers": [{"urls": ["stun:stun.l.google.com:19302"]}]},
    )

with col2:
    st.subheader("Current Mood")
    if not ctx.state.playing:
        st.info("**START** dabayein aur camera allow karein.")
    else:
        mood_box, chart_box, err_box = st.empty(), st.empty(), st.empty()
        while ctx.state.playing:
            proc = ctx.video_processor
            if proc:
                with proc.lock:
                    mood, scores, err = proc.mood, dict(proc.scores), proc.error
                label, (b, g, r) = MOODS[mood]
                mood_box.markdown(
                    f"### <span style='color: rgb({r},{g},{b})'>{label}</span>"
                    f"<br>Confidence: {scores.get(mood, 0):.1f}%",
                    unsafe_allow_html=True,
                )
                if scores:
                    chart_box.bar_chart(scores)
                if err:
                    err_box.warning(f"DeepFace: {err}")
            time.sleep(0.7)