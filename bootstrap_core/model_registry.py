REPO="Comfy-Org/MiniMax-H3"
H3={
"minimax_h3_fl2va_pruned_int8_convrot.safetensors":dict(category="diffusion_models",repo_path="diffusion_models/minimax_h3_fl2va_pruned_int8_convrot.safetensors",size_bytes=21_000_000_000,sha256="e889202c41dafb67b10d67b97f0d8541508036a6090af23425a5c2615d03c47a"),
"minimax_h3_fl2va_pruned_fp8_scaled.safetensors":dict(category="diffusion_models",repo_path="diffusion_models/minimax_h3_fl2va_pruned_fp8_scaled.safetensors",size_bytes=21_000_000_000,sha256=None),
"qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors":dict(category="text_encoders",repo_path="text_encoders/qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors",size_bytes=15_700_000_000,sha256="35a88d51044231fe332301d7a62aa81e3f2cba62febeb446e2c1e3e0ef76f2c6"),
"minimax_h3_video_vae_fp16.safetensors":dict(category="vae",repo_path="vae/minimax_h3_video_vae_fp16.safetensors",size_bytes=5_210_000_000,sha256="7c1f131492e7eddacaac9069a61b81bdd39de5cc96561e677c5eab1cdce5e522"),
"minimax_h3_audio_vae_fp32.safetensors":dict(category="vae",repo_path="vae/minimax_h3_audio_vae_fp32.safetensors",size_bytes=605_000_000,sha256="8e505d95dd1561d47abd43d4238fd40d9bb1ae9e147ed0a4cba778d76ae4db48"),
"minimax_h3_fl2v_turbo_8step_v1.0_comfyui_bf16.safetensors":dict(category="loras",repo_path="loras/minimax_h3_fl2v_turbo_8step_v1.0_comfyui_bf16.safetensors",size_bytes=1_960_000_000,sha256="2339acdf19bfe123f46b971ea35d367a84adb85de43627e1eceafa5a5b2b111e")}
for value in H3.values(): value.update(source_type="huggingface",repo=REPO,trust="official")

CUSTOM_NODES={
"VHS_VideoCombine":dict(package_name="ComfyUI-VideoHelperSuite",repo="https://github.com/Kosinkadink/ComfyUI-VideoHelperSuite",trust="known"),
"KJNodes":dict(package_name="ComfyUI-KJNodes",repo="https://github.com/kijai/ComfyUI-KJNodes",trust="known")}
