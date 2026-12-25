use image::codecs::jpeg::JpegEncoder;
use std::{
    io::Write,
    process::{Command, Stdio},
};

#[test]
fn jpeg_to_rgba() {
    let mut bytes = Vec::new();
    JpegEncoder::new(&mut bytes)
        .encode(&[120; 18], 3, 2, image::ExtendedColorType::Rgb8)
        .unwrap();
    let mut child = Command::new(env!("CARGO_BIN_EXE_pixel16-decode"))
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .spawn()
        .unwrap();
    child.stdin.take().unwrap().write_all(&bytes).unwrap();
    let result = child.wait_with_output().unwrap();
    assert!(result.status.success());
    assert_eq!(&result.stdout[..4], &3u32.to_le_bytes());
    assert_eq!(&result.stdout[4..], &[120, 120, 120, 255].repeat(6));
}
