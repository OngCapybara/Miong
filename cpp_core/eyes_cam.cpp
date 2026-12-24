#include <opencv2/opencv.hpp>
#include <iostream>
#include <vector>
#include <string>

static const std::string b64_chars = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";

std::string base64_encode(const unsigned char* bytes, size_t len) {
    std::string ret;
    int i = 0;
    unsigned char arr3[3], arr4[4];
    while (len--) {
        arr3[i++] = *(bytes++);
        if (i == 3) {
            arr4[0] = (arr3[0] & 0xfc) >> 2;
            arr4[1] = ((arr3[0] & 0x03) << 4) + ((arr3[1] & 0xf0) >> 4);
            arr4[2] = ((arr3[1] & 0x0f) << 2) + ((arr3[2] & 0xc0) >> 6);
            arr4[3] = arr3[2] & 0x3f;
            for (i = 0; i < 4; i++) ret += b64_chars[arr4[i]];
            i = 0;
        }
    }
    if (i) {
        for (int j = i; j < 3; j++) arr3[j] = '\0';
        arr4[0] = (arr3[0] & 0xfc) >> 2;
        arr4[1] = ((arr3[0] & 0x03) << 4) + ((arr3[1] & 0xf0) >> 4);
        arr4[2] = ((arr3[1] & 0x0f) << 2) + ((arr3[2] & 0xc0) >> 6);
        for (int j = 0; j < i + 1; j++) ret += b64_chars[arr4[j]];
        while (i++ < 3) ret += '=';
    }
    return ret;
}

int main(int argc, char* argv[]) {
    int cam_idx = (argc > 1) ? std::stoi(argv[1]) : 0;
    cv::VideoCapture cap(cam_idx, cv::CAP_V4L2);
    if (!cap.isOpened()) return 1;

    cv::Mat frame;
    for (int i = 0; i < 4; ++i) cap >> frame;
    cap.release();
    if (frame.empty()) return 1;

    cv::Mat resized;
    cv::resize(frame, resized, cv::Size(640, 480));
    std::vector<uchar> buf;
    cv::imencode(".jpg", resized, buf, {cv::IMWRITE_JPEG_QUALITY, 80});
    std::cout << base64_encode(buf.data(), buf.size());
    return 0;
}
