import cv2

for i in range(10):
    cap = cv2.VideoCapture(i)

    if cap.isOpened():
        ret, frame = cap.read()
        print(f"Video{i}: {ret}")

        if ret:
            cv2.imwrite(f"test_{i}.jpg", frame)

        cap.release()
