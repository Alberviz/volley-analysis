import sys

import cv2

from video_io import frame_at


def main(video, t, out_path):
    fr = frame_at(video, float(t)).copy()
    cv2.imwrite(out_path.replace(".jpg", "_raw.png"), fr)
    for x in range(0, fr.shape[1], 100):
        cv2.line(fr, (x, 0), (x, fr.shape[0]), (0, 255, 255), 1)
        cv2.putText(fr, str(x), (x + 2, 1070), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
    for y in range(0, fr.shape[0], 100):
        cv2.line(fr, (0, y), (fr.shape[1], y), (0, 255, 255), 1)
        cv2.putText(fr, str(y), (2, y - 4), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
    cv2.imwrite(out_path, fr, [cv2.IMWRITE_JPEG_QUALITY, 85])


if __name__ == "__main__":
    main(*sys.argv[1:])
