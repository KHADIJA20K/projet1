import cv2
import os
import time
import pygame
import Hand_Detector
import RPSGame
import sys
import numpy as np

pygame.init()

# Use script-relative paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def img_path(name):
    return os.path.join(BASE_DIR, 'images', name)

def music_path(name):
    return os.path.join(BASE_DIR, 'music', name)


# Optional wait
if '--wait' in sys.argv:
    try:
        input('[RPS] --wait given: press Enter when ready...')
    except:
        pass

# MUSIC
try:
    mpath = music_path('foo.wav')
    if os.path.exists(mpath):
        pygame.mixer.music.load(mpath)
        pygame.mixer.music.play(-1)
    else:
        print('[RPS] Warning: music/foo.wav not found, continuing...')
except Exception as e:
    print('[RPS] Warning: cannot load music:', e)


# --- FUNCTIONS ---

def placeholder(text):
    img = np.zeros((480, 640, 3), dtype=np.uint8)
    cv2.putText(img, text, (80, 260), cv2.FONT_HERSHEY_SIMPLEX, 4, (255,255,255), 8)
    return img

def scale_overlay(img, max_w=240, max_h=180):
    if img is None:
        return None
    h, w = img.shape[:2]
    scale = min(max_w / w, max_h / h, 1.0)
    nw, nh = int(w * scale), int(h * scale)
    return cv2.resize(img, (nw, nh), interpolation=cv2.INTER_AREA)

def intersects(a, b):
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return not (ax+aw <= bx or bx+bw <= ax or ay+ah <= by or by+bh <= ay)


# --- LOAD IMAGES ---
rock = cv2.imread(img_path('Rock.jpeg'))
paper = cv2.imread(img_path('Paper.jpeg'))
scissor = cv2.imread(img_path('Scissor.jpeg'))

# fix: create placeholders FIRST
if rock is None:
    print('[RPS] Warning: Rock image not found, creating placeholder')
    rock = placeholder('ROCK')
if paper is None:
    print('[RPS] Warning: Paper image not found, creating placeholder')
    paper = placeholder('PAPER')
if scissor is None:
    print('[RPS] Warning: Scissor image not found, creating placeholder')
    scissor = placeholder('SCISSOR')

# NOW scale safely
rock_s = scale_overlay(rock)
paper_s = scale_overlay(paper)
scissor_s = scale_overlay(scissor)

overlaylist = [scissor_s, paper_s, rock_s]   # index mapping


# --- MAIN GAME FUNCTION ---
def Run():

    detector = Hand_Detector.handDetector(detectionCon=0.75)
    pTime = 0
    wCam, hCam = 640, 480
    count = 0
    computer_score = 0
    player_score = 0
    i = 0  # overlay index

    cap = cv2.VideoCapture(0)
    cap.set(3, wCam)
    cap.set(4, hCam)
    print('[RPS] Camera open status:', cap.isOpened())

    cv2.namedWindow('Image', cv2.WINDOW_NORMAL)

    while True:
        success, img = cap.read()
        if not success:
            print('[RPS] Warning: failed to read camera')
            time.sleep(0.1)
            continue

        img = cv2.flip(img, 1)

        img = detector.findHands(img)
        myList = detector.findPosition(img, draw=False)
        faces = detector.findFaces(img)

        # Draw face boxes
        for (fx, fy, fw, fh) in faces:
            cv2.rectangle(img, (fx, fy), (fx+fw, fy+fh), (0,255,255), 2)

        # Fingers debug display
        fingers_now = detector.fingersUp(myList, handNo=0) if myList else []

        if fingers_now:
            labels = ['T','I','M','R','P']
            for idx, val in enumerate(fingers_now):
                x = 60 + idx * 40
                color = (0,200,0) if val else (0,0,200)
                cv2.circle(img, (x, hCam - 40), 12, color, -1)
                cv2.putText(img, labels[idx], (x-10, hCam - 10), cv2.FONT_HERSHEY_PLAIN, 1.2, (255,255,255), 1)

        # Overlay placement
        hO, wO = overlaylist[i].shape[:2]
        candidates = [
            (0,0),
            (wCam - wO, 0),
            (0, hCam - hO),
            (wCam - wO, hCam - hO)
        ]

        chosen = candidates[0]

        for cand in candidates:
            rect = (cand[0], cand[1], wO, hO)
            bad = False
            for f in faces:
                if intersects(rect, f):
                    bad = True
                    break
            if not bad:
                chosen = cand
                break

        ox, oy = chosen
        img[oy:oy+hO, ox:ox+wO] = overlaylist[i]

        status = ""
        count += 1

        # Countdown
        if count <= 20:
            cv2.putText(img,"1",(250,250),cv2.FONT_HERSHEY_COMPLEX,2.5,(36,255,12),6)
        elif count <= 40:
            cv2.putText(img,"2",(250,250),cv2.FONT_HERSHEY_COMPLEX,2.5,(36,255,12),6)
        elif count < 60:
            cv2.putText(img,"3",(250,250),cv2.FONT_HERSHEY_COMPLEX,2.5,(36,255,12),6)

        # Decision moment
        if count == 60:
            if len(myList) != 0:
                try:
                    fingers = detector.fingersUp(myList, handNo=0)
                    cnt = sum(1 for f in fingers if f)

                    # Default = rock
                    player_choice = 1
                    det_text = 'Rock'

                    if cnt == 5:
                        player_choice = 2
                        det_text = 'Paper'

                    elif fingers[1] and fingers[2] and not fingers[3] and not fingers[4]:
                        player_choice = 3
                        det_text = 'Scissor'

                    elif cnt == 0:
                        player_choice = 1
                        det_text = 'Rock'

                    cv2.putText(img, det_text, (200,200), cv2.FONT_HERSHEY_COMPLEX, 3, (36,255,12), 4)

                    status, player_score, computer_score, computer = RPSGame.Game(
                        player_choice,
                        player_score,
                        computer_score
                    )

                    # Overlay index
                    if computer == 1: i = 2
                    elif computer == 2: i = 1
                    else: i = 0

                except Exception as e:
                    print('[RPS] Detection error:', e)

        elif count < 70:
            cv2.putText(img, status, (250,250), cv2.FONT_HERSHEY_COMPLEX,2.5,(36,255,12),6)

        elif count == 70:
            count = 0

        # Scores
        cv2.putText(img, f"Computer Score: {computer_score}", (30,440), cv2.FONT_HERSHEY_PLAIN,1.5,(255,0,0),2)
        cv2.putText(img, f"Player Score: {player_score}", (430,440), cv2.FONT_HERSHEY_PLAIN,1.5,(255,0,0),2)

        # FPS
        cTime = time.time()
        fps = int(1/(cTime - pTime)) if (cTime - pTime) > 0 else 0
        pTime = cTime
        cv2.putText(img, f'fps: {fps}', (300,70), cv2.FONT_HERSHEY_PLAIN, 2, (255,0,0), 2)

        cv2.imshow("Image", img)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()



# Start program
if __name__ == "__main__":
    Run()
