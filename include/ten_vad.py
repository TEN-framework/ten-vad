#
#  Copyright © 2025 Agora
#  This file is part of TEN Framework, an open source project.
#  Licensed under the Apache License, Version 2.0, with certain conditions.
#  Refer to the "LICENSE" file in the root directory for more information.
#
from ctypes import c_int, c_int32, c_float, c_size_t, CDLL, c_void_p, POINTER
import numpy as np
import os
import platform

class TenVad:
    def __init__(self, hop_size: int = 256, threshold: float = 0.5):
        self.hop_size = hop_size
        self.threshold = threshold
        
        # Get the directory where this module is installed
        module_dir = os.path.dirname(os.path.abspath(__file__))
        
        linux_arches = {"x86_64": "x64", "aarch64": "aarch64"}
        machine = platform.machine()
        if platform.system() == "Linux" and machine in linux_arches:
            library_path = os.path.join("lib", "Linux", linux_arches[machine], "libten_vad.so")
            git_path = os.path.join(module_dir, "..", library_path)
            pip_path = os.path.join(module_dir, library_path)

            if os.path.exists(git_path):
                self.vad_library = CDLL(git_path)
            elif os.path.exists(pip_path):
                self.vad_library = CDLL(pip_path)
            else:
                raise FileNotFoundError("Cannot find libten_vad.so at {} or {}".format(git_path, pip_path))
                
        elif platform.system() == "Darwin":
            # Try git repo structure first
            git_path = os.path.join(module_dir, "../lib/macOS/ten_vad.framework/Versions/A/ten_vad")
            # Try installed package structure
            pip_path = os.path.join(module_dir, "lib/macOS/ten_vad.framework/Versions/A/ten_vad")
            
            if os.path.exists(git_path):
                self.vad_library = CDLL(git_path)
            elif os.path.exists(pip_path):
                self.vad_library = CDLL(pip_path)
            else:
                raise FileNotFoundError("Cannot find libten_vad at {} or {}".format(git_path, pip_path))
                
        elif platform.system().upper() == 'WINDOWS':
            if machine.upper() in ['X64', 'X86_64', 'AMD64']:
                # Try git repo structure first
                git_path = os.path.join(module_dir, "../lib/Windows/x64/ten_vad.dll")
                # Try installed package structure
                pip_path = os.path.join(module_dir, "lib/Windows/x64/ten_vad.dll")
                
                if os.path.exists(git_path):
                    self.vad_library = CDLL(git_path)
                elif os.path.exists(pip_path):
                    self.vad_library = CDLL(pip_path)
                else:
                    raise FileNotFoundError("Cannot find ten_vad.dll at {} or {}".format(git_path, pip_path))
            else:
                # Try git repo structure first
                git_path = os.path.join(module_dir, "../lib/Windows/x86/ten_vad.dll")
                # Try installed package structure
                pip_path = os.path.join(module_dir, "lib/Windows/x86/ten_vad.dll")
                
                if os.path.exists(git_path):
                    self.vad_library = CDLL(git_path)
                elif os.path.exists(pip_path):
                    self.vad_library = CDLL(pip_path)
                else:
                    raise FileNotFoundError("Cannot find ten_vad.dll at {} or {}".format(git_path, pip_path))
        else:
            raise NotImplementedError("Unsupported platform: {} {}".format(platform.system(), machine))
        self.vad_handler = c_void_p(0)
        self.out_probability = c_float()
        self.out_flags = c_int32()

        self.vad_library.ten_vad_create.argtypes = [
            POINTER(c_void_p),
            c_size_t,
            c_float,
        ]
        self.vad_library.ten_vad_create.restype = c_int

        self.vad_library.ten_vad_destroy.argtypes = [POINTER(c_void_p)]
        self.vad_library.ten_vad_destroy.restype = c_int

        self.vad_library.ten_vad_process.argtypes = [
            c_void_p,
            c_void_p,
            c_size_t,
            POINTER(c_float),
            POINTER(c_int32),
        ]
        self.vad_library.ten_vad_process.restype = c_int
        self.create_and_init_handler()
    
    def create_and_init_handler(self):
        result = self.vad_library.ten_vad_create(
            POINTER(c_void_p)(self.vad_handler),
            c_size_t(self.hop_size),
            c_float(self.threshold),
        )
        if result != 0:
            raise RuntimeError("[TEN VAD]: create handler failure!")

    def __del__(self):
        if not getattr(self, "vad_handler", None):
            return
        result = self.vad_library.ten_vad_destroy(
            POINTER(c_void_p)(self.vad_handler)
        )
        if result != 0:
            raise RuntimeError("[TEN VAD]: destroy handler failure!")
    
    def get_input_data(self, audio_data: np.ndarray):
        # Explicit checks rather than assert: python -O would skip an assert and
        # let the native code read hop_size int16 samples past a smaller buffer.
        audio_data = np.squeeze(audio_data)
        if len(audio_data.shape) != 1 or audio_data.shape[0] != self.hop_size:
            raise ValueError(
                "[TEN VAD]: audio data shape should be [{}]".format(self.hop_size)
            )
        if type(audio_data[0]) != np.int16:
            raise TypeError("[TEN VAD]: audio data type error, must be int16")
        audio_data = np.ascontiguousarray(audio_data)
        return audio_data.ctypes.data_as(c_void_p)
    
    def process(self, audio_data: np.ndarray):
        input_pointer = self.get_input_data(audio_data)
        result = self.vad_library.ten_vad_process(
            self.vad_handler,
            input_pointer,
            c_size_t(self.hop_size),
            POINTER(c_float)(self.out_probability),
            POINTER(c_int32)(self.out_flags),
        )
        # On failure the outputs still hold the previous frame's values.
        if result != 0:
            raise RuntimeError("[TEN VAD]: process failure!")
        return self.out_probability.value, self.out_flags.value


