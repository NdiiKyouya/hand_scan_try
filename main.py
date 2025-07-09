import cv2
import mediapipe as mp
import numpy as np
import threading
import subprocess
import os
import time

# Load gambar telapak tangan template 
template = cv2.imread('hand_template.png', cv2.IMREAD_UNCHANGED)
if template is None:
    print("Warning: hand_template.png not found, creating default template...")
    template = np.zeros((250, 250, 4), dtype=np.uint8)
    # Create a more detailed hand template
    cv2.circle(template, (125, 125), 100, (0, 255, 0, 180), 3)
    # Palm area
    cv2.circle(template, (125, 140), 60, (0, 255, 0, 120), 2)
    # Fingers
    cv2.line(template, (125, 80), (125, 40), (0, 255, 0, 200), 8)  # Middle finger
    cv2.line(template, (105, 85), (95, 45), (0, 255, 0, 200), 6)   # Index finger
    cv2.line(template, (145, 85), (155, 45), (0, 255, 0, 200), 6)  # Ring finger
    cv2.line(template, (85, 120), (60, 100), (0, 255, 0, 200), 6)  # Thumb
    cv2.line(template, (165, 90), (175, 50), (0, 255, 0, 200), 5)  # Pinky
    cv2.putText(template, "ALIGN", (85, 125), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0, 255), 2)

template_h, template_w = template.shape[:2]

# Set window size untuk 16:9 aspect ratio
WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 720

# Inisialisasi kamera
cap = cv2.VideoCapture(0)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

# Mediapipe untuk deteksi tangan
mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils

hands = mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=1,  # Focus on one hand for better precision
    min_detection_confidence=0.7,  # Higher confidence for better accuracy
    min_tracking_confidence=0.7
)

# Global variables for video playback
video_playing = False
video_thread = None
audio_process = None
audio_available = True

def check_video_file():
    """Check if vid.mp4 exists and has audio"""
    global audio_available
    if not os.path.exists('vid.mp4'):
        print("Warning: vid.mp4 not found!")
        audio_available = False
        return False
    
    try:
        subprocess.run(['ffmpeg', '-version'], capture_output=True, check=True)
        audio_available = True
        print("✅ Audio support: ON (ffmpeg available)")
    except:
        print("⚠️ ffmpeg not found. Video will play without audio.")
        audio_available = False
    
    return True

def play_video_with_audio():
    """Play video with synchronized audio"""
    global video_playing, audio_process
    
    video = cv2.VideoCapture('vid.mp4')
    if not video.isOpened():
        print("Error: Could not open vid.mp4")
        video_playing = False
        return
    
    # Start audio playback
    audio_player = None
    if audio_available:
        try:
            audio_player = subprocess.Popen([
                'ffplay', '-nodisp', '-autoexit', '-volume', '50', 'vid.mp4'
            ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            print("🔊 Audio started")
        except:
            print("Could not start audio playback")
    
    fps = video.get(cv2.CAP_PROP_FPS)
    frame_delay = 1.0 / fps if fps > 0 else 1.0 / 30
    total_frames = int(video.get(cv2.CAP_PROP_FRAME_COUNT))
    current_frame = 0
    
    print(f"🎬 Playing video: {total_frames} frames at {fps} FPS")
    start_time = time.time()
    
    while video.isOpened() and video_playing:
        ret_vid, frame_vid = video.read()
        if not ret_vid:
            print("📹 Video ended")
            break
        
        current_frame += 1
        frame_vid = cv2.resize(frame_vid, (WINDOW_WIDTH, WINDOW_HEIGHT))
        
        # Add video overlay
        overlay_height = 80
        overlay = np.zeros((overlay_height, WINDOW_WIDTH, 3), dtype=np.uint8)
        
        # Progress bar
        progress = current_frame / total_frames
        bar_width = int(WINDOW_WIDTH * 0.6)
        bar_x = (WINDOW_WIDTH - bar_width) // 2
        cv2.rectangle(overlay, (bar_x, 45), (bar_x + bar_width, 60), (50, 50, 50), -1)
        cv2.rectangle(overlay, (bar_x, 45), (bar_x + int(bar_width * progress), 60), (0, 255, 0), -1)
        
        cv2.putText(overlay, "🎬 PLAYING VIDEO WITH AUDIO", (30, 30), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
        
        audio_status = "🔊 Audio ON" if audio_available else "🔇 Audio OFF"
        cv2.putText(overlay, audio_status, (WINDOW_WIDTH - 200, 30), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
        cv2.putText(overlay, "Press ESC to return", (WINDOW_WIDTH - 200, 50), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        
        alpha = 0.8
        frame_vid[0:overlay_height] = cv2.addWeighted(
            frame_vid[0:overlay_height], alpha, overlay, 1-alpha, 0
        )
        
        cv2.imshow('Hand Scanner', frame_vid)
        
        elapsed = time.time() - start_time
        expected_time = current_frame * frame_delay
        if elapsed < expected_time:
            time.sleep(expected_time - elapsed)
        
        key = cv2.waitKey(1) & 0xFF
        if key == 27:
            break
    
    if audio_player:
        try:
            audio_player.terminate()
            audio_player.wait(timeout=2)
        except:
            try:
                audio_player.kill()
            except:
                pass
    
    video.release()
    video_playing = False
    print("🛑 Video playback stopped")

def overlay_image_alpha(img, img_overlay, pos):
    x, y = pos
    h, w = img.shape[:2]
    overlay_h, overlay_w = img_overlay.shape[:2]
    
    if x < 0 or y < 0 or x + overlay_w > w or y + overlay_h > h:
        return
    
    if img_overlay.shape[2] == 4:
        alpha_overlay = img_overlay[:, :, 3] / 255.0
        alpha_background = 1.0 - alpha_overlay
        
        for c in range(0, 3):
            img[y:y+overlay_h, x:x+overlay_w, c] = (
                alpha_overlay * img_overlay[:, :, c] +
                alpha_background * img[y:y+overlay_h, x:x+overlay_w, c]
            )
    else:
        img[y:y+overlay_h, x:x+overlay_w] = img_overlay

def calculate_precise_hand_center(hand_landmarks, w, h):
    """Calculate precise hand center using palm landmarks"""
    landmarks = hand_landmarks.landmark
    
    # Use palm landmarks for more accurate center calculation
    # Palm landmarks: 0 (wrist), 1, 5, 9, 13, 17 (base of fingers)
    palm_landmarks = [0, 1, 5, 9, 13, 17]
    
    palm_x = sum([landmarks[i].x for i in palm_landmarks]) / len(palm_landmarks)
    palm_y = sum([landmarks[i].y for i in palm_landmarks]) / len(palm_landmarks)
    
    center_x = int(palm_x * w)
    center_y = int(palm_y * h)
    
    return center_x, center_y

def calculate_hand_orientation(hand_landmarks):
    """Calculate hand orientation and size for better alignment"""
    landmarks = hand_landmarks.landmark
    
    # Calculate hand size using distance between wrist and middle finger tip
    wrist = landmarks[0]
    middle_tip = landmarks[12]
    
    hand_length = ((middle_tip.x - wrist.x)**2 + (middle_tip.y - wrist.y)**2)**0.5
    
    # Calculate hand width using distance between thumb and pinky base
    thumb_base = landmarks[1]
    pinky_base = landmarks[17]
    
    hand_width = ((pinky_base.x - thumb_base.x)**2 + (pinky_base.y - thumb_base.y)**2)**0.5
    
    return hand_length, hand_width

def is_hand_aligned_with_template(hand_landmarks, template_center, template_size, w, h):
    """Check if hand is properly aligned with template"""
    landmarks = hand_landmarks.landmark
    template_x, template_y = template_center
    template_w, template_h = template_size
    
    # Calculate precise hand center
    hand_center_x, hand_center_y = calculate_precise_hand_center(hand_landmarks, w, h)
    
    # Template center in pixels
    template_center_x = template_x + template_w // 2
    template_center_y = template_y + template_h // 2
    
    # Check alignment with smaller tolerance for precision
    alignment_tolerance = 60  # Reduced tolerance for better precision
    
    center_aligned = (abs(hand_center_x - template_center_x) < alignment_tolerance and
                     abs(hand_center_y - template_center_y) < alignment_tolerance)
    
    # Check if key landmarks are within template bounds
    key_landmarks = [0, 4, 8, 12, 16, 20]  # Wrist, thumb tip, finger tips
    landmarks_in_template = 0
    
    for landmark_idx in key_landmarks:
        lm = landmarks[landmark_idx]
        lm_x, lm_y = int(lm.x * w), int(lm.y * h)
        
        if (template_x - 30 < lm_x < template_x + template_w + 30 and
            template_y - 30 < lm_y < template_y + template_h + 30):
            landmarks_in_template += 1
    
    # Require at least 4 out of 6 key landmarks to be in template area
    landmarks_aligned = landmarks_in_template >= 4
    
    return center_aligned and landmarks_aligned, hand_center_x, hand_center_y

def draw_alignment_guides(frame, template_center, template_size, hand_center=None, alignment_score=0):
    """Draw alignment guides to help user position hand correctly"""
    template_x, template_y = template_center
    template_w, template_h = template_size
    
    # Template center
    template_center_x = template_x + template_w // 2
    template_center_y = template_y + template_h // 2
    
    # Draw crosshair at template center
    cv2.line(frame, (template_center_x - 20, template_center_y), 
             (template_center_x + 20, template_center_y), (0, 255, 255), 2)
    cv2.line(frame, (template_center_x, template_center_y - 20), 
             (template_center_x, template_center_y + 20), (0, 255, 255), 2)
    
    # Draw alignment circle
    cv2.circle(frame, (template_center_x, template_center_y), 60, (0, 255, 255), 2)
    
    if hand_center:
        hand_x, hand_y = hand_center
        
        # Draw line from hand center to template center
        cv2.line(frame, (hand_x, hand_y), (template_center_x, template_center_y), 
                (255, 255, 0), 2)
        
        # Draw hand center
        cv2.circle(frame, (hand_x, hand_y), 8, (255, 0, 255), -1)
        cv2.circle(frame, (hand_x, hand_y), 12, (255, 255, 255), 2)
        
        # Calculate distance for alignment feedback
        distance = ((hand_x - template_center_x)**2 + (hand_y - template_center_y)**2)**0.5
        
        # Alignment feedback text
        if distance < 30:
            alignment_text = "✅ PERFECT ALIGNMENT"
            alignment_color = (0, 255, 0)
        elif distance < 60:
            alignment_text = "🎯 GOOD ALIGNMENT"
            alignment_color = (0, 255, 255)
        else:
            alignment_text = "❌ ADJUST POSITION"
            alignment_color = (0, 0, 255)
        
        # Draw alignment feedback
        cv2.putText(frame, alignment_text, (template_x, template_y - 100), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.8, alignment_color, 2)
        
        # Draw distance indicator
        cv2.putText(frame, f"Distance: {int(distance)}px", (template_x, template_y - 70), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

def draw_hand_detector_ui(frame, center_x, center_y, template_w, template_h, hand_aligned=False, alignment_score=0):
    """Draw hand detector UI elements with alignment feedback"""
    if hand_aligned:
        detector_color = (0, 255, 0)  # Green when aligned
        detector_thickness = 4
        status_text = "🎬 HAND ALIGNED - STARTING VIDEO..."
        status_color = (0, 255, 0)
    else:
        detector_color = (255, 165, 0)  # Orange when not aligned
        detector_thickness = 2
        status_text = "👋 ALIGN HAND WITH TEMPLATE"
        status_color = (255, 165, 0)
    
    # Main detection rectangle
    cv2.rectangle(frame, 
                 (center_x - 40, center_y - 40), 
                 (center_x + template_w + 40, center_y + template_h + 40), 
                 detector_color, detector_thickness)
    
    # Corner markers with enhanced visibility
    corner_length = 50
    corners = [
        (center_x - 40, center_y - 40),
        (center_x + template_w + 40, center_y - 40),
        (center_x - 40, center_y + template_h + 40),
        (center_x + template_w + 40, center_y + template_h + 40)
    ]
    
    for i, (cx, cy) in enumerate(corners):
        if i == 0:  # Top-left
            cv2.line(frame, (cx, cy), (cx + corner_length, cy), detector_color, detector_thickness)
            cv2.line(frame, (cx, cy), (cx, cy + corner_length), detector_color, detector_thickness)
        elif i == 1:  # Top-right
            cv2.line(frame, (cx, cy), (cx - corner_length, cy), detector_color, detector_thickness)
            cv2.line(frame, (cx, cy), (cx, cy + corner_length), detector_color, detector_thickness)
        elif i == 2:  # Bottom-left
            cv2.line(frame, (cx, cy), (cx + corner_length, cy), detector_color, detector_thickness)
            cv2.line(frame, (cx, cy), (cx, cy - corner_length), detector_color, detector_thickness)
        else:  # Bottom-right
            cv2.line(frame, (cx, cy), (cx - corner_length, cy), detector_color, detector_thickness)
            cv2.line(frame, (cx, cy), (cx, cy - corner_length), detector_color, detector_thickness)
    
    # Status indicator with larger text
    text_size = cv2.getTextSize(status_text, cv2.FONT_HERSHEY_SIMPLEX, 0.9, 2)[0]
    cv2.rectangle(frame, 
                 (center_x + template_w//2 - text_size[0]//2 - 20, center_y - 90),
                 (center_x + template_w//2 + text_size[0]//2 + 20, center_y - 45),
                 (0, 0, 0), -1)
    
    cv2.putText(frame, status_text, 
               (center_x + template_w//2 - text_size[0]//2, center_y - 60), 
               cv2.FONT_HERSHEY_SIMPLEX, 0.9, status_color, 2)
    
    # Alignment score bar
    if alignment_score > 0:
        bar_width = 200
        bar_height = 10
        bar_x = center_x + template_w//2 - bar_width//2
        bar_y = center_y - 30
        
        cv2.rectangle(frame, (bar_x, bar_y), (bar_x + bar_width, bar_y + bar_height), (50, 50, 50), -1)
        cv2.rectangle(frame, (bar_x, bar_y), (bar_x + int(bar_width * alignment_score), bar_y + bar_height), 
                     (0, 255, 0), -1)
        
        cv2.putText(frame, f"Alignment: {int(alignment_score * 100)}%", 
                   (bar_x, bar_y - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

def draw_ui_panel(frame):
    """Draw main UI panel"""
    h, w = frame.shape[:2]
    
    # Top panel
    cv2.rectangle(frame, (0, 0), (w, 80), (0, 0, 0), -1)
    cv2.rectangle(frame, (0, 0), (w, 80), (100, 100, 100), 3)
    
    audio_icon = "🔊" if audio_available else "🔇"
    cv2.putText(frame, f"{audio_icon} PRECISE HAND ALIGNMENT SCANNER", (30, 45), 
               cv2.FONT_HERSHEY_SIMPLEX, 1.2, (255, 255, 255), 3)
    
    cv2.putText(frame, "Align your hand precisely with the template to trigger video", (30, 70), 
               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (200, 200, 200), 2)
    
    # Bottom panel
    cv2.rectangle(frame, (0, h-60), (w, h), (0, 0, 0), -1)
    cv2.rectangle(frame, (0, h-60), (w, h), (100, 100, 100), 3)
    
    cv2.putText(frame, "ESC: Exit", (30, h-25), 
               cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
    cv2.putText(frame, "SPACE: Reset", (180, h-25), 
               cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
    
    # Status in bottom panel
    video_status = "🎬 Playing" if video_playing else "⏹️ Stopped"
    audio_status = "🔊 Audio ON" if audio_available else "🔇 Audio OFF"
    
    cv2.putText(frame, f"Video: {video_status}", (w//2 - 100, h-25), 
               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0) if video_playing else (200, 200, 200), 2)
    cv2.putText(frame, f"Audio: {audio_status}", (w//2 + 150, h-25), 
               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255) if audio_available else (255, 100, 100), 2)

# Initialize
print("🚀 Initializing Precise Hand Alignment Scanner...")
video_exists = check_video_file()

if not video_exists:
    print("❌ vid.mp4 not found! Please add your video file.")
else:
    print("✅ vid.mp4 found!")

cv2.namedWindow('Hand Scanner', cv2.WINDOW_NORMAL)
cv2.resizeWindow('Hand Scanner', WINDOW_WIDTH, WINDOW_HEIGHT)

print("\n🎯 Precise Hand Alignment Scanner Started!")
print("Features:")
print("- ✅ Precise hand-template alignment detection")
print("- ✅ Visual alignment guides and feedback")
print("- ✅ Enhanced hand center calculation")
print("- ✅ Video trigger with perfect alignment")
print("\nAlign your hand with the template to trigger video!")

frame_count = 0
fps = 0

while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        print("Failed to read from camera")
        break
    
    frame_count += 1
    
    frame = cv2.resize(frame, (WINDOW_WIDTH, WINDOW_HEIGHT))
    frame = cv2.flip(frame, 1)
    h, w, _ = frame.shape
    
    # Calculate template position (center of screen)
    center_x = w // 2 - template_w // 2
    center_y = h // 2 - template_h // 2
    
    draw_ui_panel(frame)
    
    # Convert BGR to RGB for MediaPipe
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = hands.process(rgb_frame)
    
    hand_aligned = False
    hand_center = None
    alignment_score = 0
    
    if results.multi_hand_landmarks:
        for hand_landmarks in results.multi_hand_landmarks:
            # Draw enhanced hand landmarks
            mp_drawing.draw_landmarks(
                frame, hand_landmarks, mp_hands.HAND_CONNECTIONS,
                mp_drawing.DrawingSpec(color=(0, 255, 255), thickness=3, circle_radius=3),
                mp_drawing.DrawingSpec(color=(0, 255, 0), thickness=4)
            )
            
            # Check precise alignment
            hand_aligned, hand_center_x, hand_center_y = is_hand_aligned_with_template(
                hand_landmarks, (center_x, center_y), (template_w, template_h), w, h
            )
            
            hand_center = (hand_center_x, hand_center_y)
            
            # Calculate alignment score for feedback
            template_center_x = center_x + template_w // 2
            template_center_y = center_y + template_h // 2
            distance = ((hand_center_x - template_center_x)**2 + (hand_center_y - template_center_y)**2)**0.5
            alignment_score = max(0, 1 - distance / 100)  # Score from 0 to 1
            
            # Start video if perfectly aligned
            if hand_aligned and not video_playing and video_exists:
                print("🎯 Perfect hand alignment detected! Starting video...")
                video_playing = True
                video_thread = threading.Thread(target=play_video_with_audio)
                video_thread.daemon = True
                video_thread.start()
    
    # Only show template and UI if video is not playing
    if not video_playing:
        # Overlay template with enhanced visibility
        overlay_image_alpha(frame, template, (center_x, center_y))
        
        # Draw alignment guides
        draw_alignment_guides(frame, (center_x, center_y), (template_w, template_h), 
                            hand_center, alignment_score)
        
        # Draw detector UI with alignment feedback
        draw_hand_detector_ui(frame, center_x, center_y, template_w, template_h, 
                            hand_aligned, alignment_score)
        
        if frame_count % 30 == 0:
            fps = 30
        
        cv2.putText(frame, f"FPS: {fps}", (w-120, h-25), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        
        cv2.imshow('Hand Scanner', frame)
    
    key = cv2.waitKey(5) & 0xFF
    if key == 27:
        video_playing = False
        break
    elif key == 32:
        print("🔄 Detector reset")
        video_playing = False

# Cleanup
print("🛑 Shutting down...")
video_playing = False
cap.release()
cv2.destroyAllWindows()
print("✅ Precise Hand Scanner closed successfully!")