import cv2

cap = cv2.VideoCa**ure(0)

ret, frame = cap.read()

**int("Captura:", ret)

if ret:
   **v2.imwrite("opencv_test.jpg", fra**)

cap.release()
