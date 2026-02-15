import argparse
import time
import numpy as np
import imageio.v2 as imageio

import moderngl
import moderngl_window as mglw
import time as time_module


FRAG_SHADER = r"""
#version 330

uniform float u_time;
uniform vec2  u_res;   // width, height

in vec2 v_uv;
out vec4 f_color;

// ------------------------------
// Helpers for smooth-random palette
// ------------------------------
float hash(float n) { return fract(sin(n) * 43758.5453); }
vec3 hash3(float n) { return vec3(hash(n + 1.0), hash(n + 2.0), hash(n + 3.0)); }

// Smoothly randomized palette that morphs over time (no hard pops)
vec3 palette(float t) {
    float rate = 0.10;                // how often the palette changes (smaller = slower)
    float seg = floor(u_time * rate);
    float f   = fract(u_time * rate);
    float s   = smoothstep(0.0, 1.0, f);

    vec3 A1 = hash3(seg * 10.0);
    vec3 B1 = hash3(seg * 10.0 + 3.3);
    vec3 D1 = hash3(seg * 10.0 + 7.7);

    vec3 A2 = hash3((seg + 1.0) * 10.0);
    vec3 B2 = hash3((seg + 1.0) * 10.0 + 3.3);
    vec3 D2 = hash3((seg + 1.0) * 10.0 + 7.7);

    vec3 a = mix(A1 * 0.15, A2 * 0.15, s);
    vec3 b = mix(B1 * 0.85, B2 * 0.85, s);
    vec3 d = mix(D1, D2, s);

    return a + b * cos(6.28318 * (vec3(1.0) * t + d));
}

// ------------------------------
// Julia iterations (different fractal family)
// ------------------------------
float julia(vec2 z, vec2 c) {
    float m2 = 0.0;
    float iter = 0.0;

    const float MAX_IT = 220.0;

    for (int i = 0; i < 220; i++) {
        z = vec2(z.x*z.x - z.y*z.y, 2.0*z.x*z.y) + c;
        m2 = dot(z, z);
        if (m2 > 4.0) { iter = float(i); break; }
        iter = float(i);
    }

    float sm = iter;
    if (m2 > 4.0) sm = iter - log2(log2(m2)) + 4.0;
    return sm / MAX_IT;
}

// ------------------------------
// Mandelbrot iterations
// ------------------------------
float mandelbrot(vec2 c) {
    vec2 z = vec2(0.0);
    float m2 = 0.0;
    float iter = 0.0;

    const float MAX_IT = 220.0;

    for (int i = 0; i < 220; i++) {
        z = vec2(z.x*z.x - z.y*z.y, 2.0*z.x*z.y) + c;
        m2 = dot(z, z);
        if (m2 > 4.0) {
            iter = float(i);
            break;
        }
        iter = float(i);
    }

    // Smooth coloring
    float sm = iter;
    if (m2 > 4.0) {
        sm = iter - log2(log2(m2)) + 4.0;
    }
    return sm / MAX_IT;
}

void main() {
    // v_uv in [-1,1] range with correct aspect
    vec2 uv = v_uv;
    float aspect = u_res.x / u_res.y;
    uv.x *= aspect;

    float t = u_time;

    float ang = 0.25 * sin(t*0.10);
    mat2 R = mat2(cos(ang), -sin(ang), sin(ang), cos(ang));
    uv = R * uv;




    // ---- Tunnel warp (screen-saver vibe) ----
    float r = length(uv);
    float a = atan(uv.y, uv.x);

    float inv = 1.0 / max(r, 0.02);
    float z = inv + t * 0.75;
    float stripes = sin(8.0*a + 5.0*z);

    vec2 warp = vec2(
        0.12 * sin(3.0*a + 2.0*z + t*0.4),
        0.12 * cos(2.0*a + 3.0*z - t*0.3)
    );

    // ---- Mandelbrot camera ----
    vec2 center = vec2(-0.55, 0.0) + 0.05*vec2(sin(t*0.12), cos(t*0.10));
    float zoom = 1.60 + 0.55*sin(t*0.12);


    vec2 c = center + (uv/zoom) + (warp/zoom);

    // Julia constant: slowly morphs over time (keeps it fresh)
    vec2 jc = vec2(-0.80, 0.156) + 0.12 * vec2(sin(t*0.17), cos(t*0.13));

    // Use your existing 'c' as the starting z for Julia
    float m = julia(c, jc);


    // ---- Color mix: fractal + tunnel lighting ----
    float glow = pow(1.0 - clamp(r, 0.0, 1.0), 2.5);
    float edge = smoothstep(0.15, 0.95, m);

    vec3 col = palette(m + 0.08*stripes);

    col *= (0.55 + 0.45*sin(2.0*z + t*0.2));
    col += 0.35*glow;

    col = pow(col, vec3(0.85));
    col = col * (0.9 + 0.25*edge);

    f_color = vec4(col, 1.0);
}
"""
VERT_SHADER = r"""
#version 330
in vec2 in_pos;
out vec2 v_uv;

void main() {
    v_uv = in_pos;                 // [-1, 1]
    gl_Position = vec4(in_pos, 0.0, 1.0);
}
"""



class FractalApp(mglw.WindowConfig):
    gl_version = (3, 3)
    title = "Mandel + Tunnel (ModernGL)"
    window_size = (1280, 720)  # 16:9
    aspect_ratio = 16 / 9
    resizable = True

    # Recording (defaults)
    record = False
    out_path = "mandel_tunnel.mp4"
    fps = 30
    seconds = 120
    



    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.prog = self.ctx.program(vertex_shader=VERT_SHADER, fragment_shader=FRAG_SHADER)

        # Fullscreen quad (two triangles)
        vertices = np.array([
            -1.0, -1.0,
             1.0, -1.0,
            -1.0,  1.0,
            -1.0,  1.0,
             1.0, -1.0,
             1.0,  1.0,
        ], dtype="f4")

        self.vbo = self.ctx.buffer(vertices.tobytes())
        self.vao = self.ctx.simple_vertex_array(self.prog, self.vbo, "in_pos")

        self.writer = None
        self.rec_start = None
        self.last_print = 0.0
        self.frame_count = 0


        if self.record:
            self.writer = imageio.get_writer(self.out_path, fps=self.fps, codec="libx264", quality=8)
            self.rec_start = time_module.time()
            print(f"[REC] START seconds={self.seconds} fps={self.fps} out={self.out_path}")
        else:
            print("[INFO] Preview mode")





    def on_render(self, time: float, frame_time: float):
        w, h = self.wnd.size
        self.ctx.viewport = (0, 0, w, h)

        # Decide what time to feed the shader
        if self.record and self.writer is not None:
            # Offline render time: fixed step for perfect smooth video
            t = self.frame_count / float(self.fps)
        else:
            # Live preview time
            t = float(time)

        self.prog["u_time"].value = float(t)
        self.prog["u_res"].value = (float(w), float(h))

        self.ctx.clear(0.0, 0.0, 0.0, 1.0)
        self.vao.render(moderngl.TRIANGLES)

        if self.record and self.writer is not None:
            data = self.ctx.screen.read(
                viewport=(0, 0, w, h),
                components=3,
                alignment=1
            )
            frame = np.frombuffer(data, dtype=np.uint8).reshape((h, w, 3))
            frame = np.flipud(frame)
            self.writer.append_data(frame)

            self.frame_count += 1

            # Stop after exactly N frames
            max_frames = int(self.seconds * self.fps)
            if self.frame_count % self.fps == 0:
                secs_done = self.frame_count / self.fps
                print(f"[REC] frames={self.frame_count}/{max_frames} ({secs_done:.0f}s/{self.seconds}s)")

            if self.frame_count >= max_frames:
                self.writer.close()
                print("[REC] DONE -> closing window")
                self.wnd.close()





def main():
    import sys

    # If you pass "--record" anywhere, enable recording
    if "--record" in sys.argv:
        FractalApp.record = True
        # Optional quick overrides (edit here if you want):
        FractalApp.out_path = "mandel_tunnel_2min.mp4"
        FractalApp.fps = 30
        FractalApp.seconds = 60

        # Remove our flag so moderngl-window doesn't complain
        sys.argv = [a for a in sys.argv if a != "--record"]

    mglw.run_window_config(FractalApp)


if __name__ == "__main__":
    main()
