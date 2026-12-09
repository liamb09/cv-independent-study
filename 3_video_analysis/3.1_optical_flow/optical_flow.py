import numpy as np
import math
from PIL import Image
import cv2

sobel = (
    np.array([
        [-1, 0, 1],
        [-2, 0, 2],
        [-1, 0, 1]
    ]),
    np.array([
        [1, 2, 1],
        [0, 0, 0],
        [-1, -2, -1]
    ])
)

def compress_frame (pixel_grid, factor):
    height, width = pixel_grid.shape
    new_grid = np.zeros((math.ceil(height/factor), math.ceil(width/factor)))
    for row in range(0, len(pixel_grid), factor):
        for col in range(0, len(pixel_grid[0]), factor):
            sum = 0
            num_pixels = factor*factor
            for i in range(factor):
                if row+i >= len(pixel_grid):
                    num_pixels -= factor
                    continue
                for j in range(factor):
                    if col+j >= len(pixel_grid[0]):
                        num_pixels -= 1
                        continue
                    sum += pixel_grid[row+i][col+j]
            new_grid[row//factor][col//factor] = sum / num_pixels
    return new_grid

def gaussian (pixel_grid, sigma):
    kernel_size = 2 * math.ceil(3*sigma) + 1
    variance = sigma ** 2

    hor_kernel = np.array([[0 for i in range(kernel_size)]]).astype(float)
    ver_kernel = np.array([[0] for i in range(kernel_size)]).astype(float)

    for i in range(kernel_size):
        val = math.e ** (-0.5 * ((i - math.floor(kernel_size/2))**2) / variance)
        hor_kernel[0][i] = val / (2 * math.pi * variance)
        ver_kernel[i][0] = val

    # print(hor_kernel, "\n", ver_kernel)
    
    blurred = cv2.filter2D(pixel_grid, -1, hor_kernel)
    blurred = cv2.filter2D(blurred, -1, ver_kernel)

    return blurred

def display_normal_flow (I_x, I_y, I_t, compression_factor):
    normal_flow = np.zeros((I_x.shape[0]*compression_factor, I_x.shape[1]*compression_factor))
    mag_max = math.sqrt(np.max(I_x)**2 + np.max(I_y)**2)
    width = 1
    for row in range(len(I_x)):
        for col in range(len(I_x[0])):
            if abs(I_x[row][col]) < 0.0001 and abs(I_y[row][col]) < 0.0001:
                continue
            center = (int(compression_factor*(col + 0.5)), int(compression_factor*(row + 0.5)))
            # grad_mag = math.sqrt(I_x[row][col]**2 + I_y[row][col]**2)
            # grad_mag = abs(I_t[row][col]) / (I_x[row][col]**2 + I_y[row][col]**2)
            # gradient = (I_x[row][col]*grad_mag*10, I_y[row][col]*grad_mag*10)

            grad_mag = math.sqrt(I_x[row][col]**2 + I_y[row][col]**2)
            gradient = (I_x[row][col]/4, I_y[row][col]/4)
            cv2.line(normal_flow, center, (int(center[0] + gradient[0]), int(center[1] + gradient[1])), grad_mag, width)
            cv2.line(normal_flow,
                (int(center[0] + gradient[0]), int(center[1] + gradient[1])),
                (int(center[0] + gradient[0]*0.7 - gradient[1]*0.2), int(center[1] + gradient[1]*0.7 + gradient[0]*0.2)),
                grad_mag, width
            )
            cv2.line(normal_flow,
                (int(center[0] + gradient[0]), int(center[1] + gradient[1])),
                (int(center[0] + gradient[0]*0.7 + gradient[1]*0.2), int(center[1] + gradient[1]*0.7 - gradient[0]*0.2)),
                grad_mag, width
            )
            # print(center)
            # print(round(I_t[row][col], 2), round(I_x[row][col], 2), round(I_y[row][col], 2))
            if gradient[0] > 100 or gradient[1] > 100:
                print((int(gradient[0]), int(gradient[1])))
                print(grad_mag)
                print(I_x[row][col])
                print()
            # print(center, "->", (int(center[0] + gradient[0]), int(center[1] + gradient[1])), "\n")
    # clean_flow = np.nan_to_num(normal_flow, nan=0.0, posinf=255.0, neginf=0.0)
    # clean_flow = np.clip(clean_flow, 0, 255).astype(np.uint8)

    Image.fromarray(normal_flow.astype(np.uint8)).save("normal_flow.png")

def lucas_kanade (frame1, frame2, dt, initial_compression_factor=32, window_size=5):
    # initial_compression_factor is the factor by which to compress the frames for the first pass
    frame1_compressed = compress_frame(frame1, initial_compression_factor)
    frame2_compressed = compress_frame(frame2, initial_compression_factor)

    sigma = 5
    smoothed1 = gaussian(frame1_compressed, sigma)
    smoothed2 = gaussian(frame2_compressed, sigma)
    Image.fromarray(smoothed1.astype(np.uint8)).save("compressed_frame1.png")
    Image.fromarray(smoothed2.astype(np.uint8)).save("compressed_frame2.png")

    I_x = cv2.filter2D(smoothed1, -1, sobel[0])
    I_y = cv2.filter2D(smoothed1, -1, sobel[1])
    I_t = (smoothed2 - smoothed1)/dt

    display_normal_flow(I_x, I_y, I_t, initial_compression_factor)

    I_x = (I_x - np.min(I_x)) / (np.max(I_x) - np.min(I_x))*255
    I_y = (I_y - np.min(I_y)) / (np.max(I_y) - np.min(I_y))*255
    I_t = (I_t - np.min(I_t)) / (np.max(I_t) - np.min(I_t))*255
    height, width = I_x.shape

    for row in range(len(I_x)):
        for col in range(len(I_x[0])):
            A = np.zeros((window_size**2, 2))
            B = np.zeros((window_size**2,))

            for win_r in range(-(window_size//2), window_size//2+1):
                for win_c in range(-(window_size//2), window_size//2+1):
                    if 0 <= row + win_r < len(I_x) and 0 <= col + win_c < len(I_x[0]):
                        pass

    Image.fromarray(I_x.astype(np.uint8)).save("ix.png")
    Image.fromarray(I_y.astype(np.uint8)).save("iy.png")
    Image.fromarray(I_t.astype(np.uint8)).save("it.png")