use image::{
    DynamicImage, ImageDecoder,
    codecs::{jpeg::JpegDecoder, png::PngDecoder},
};
use moxcms::{ColorProfile, Layout};
use std::{
    error::Error,
    io::{self, Cursor, Read, Write},
    process::ExitCode,
};

fn decode() -> Result<ExitCode, Box<dyn Error>> {
    let mut bytes = Vec::new();
    io::stdin().read_to_end(&mut bytes)?;
    let input = Cursor::new(&bytes);
    let mut decoder: Box<dyn ImageDecoder> = if bytes.starts_with(b"\x89PNG") {
        let png = PngDecoder::new(input)?;
        if png.is_apng()? || !bytes.ends_with(b"\0\0\0\0IEND\xaeB\x60\x82") {
            return Err("expected still PNG".into());
        }
        Box::new(png)
    } else {
        if !bytes.ends_with(b"\xff\xd9") {
            return Err("missing JPEG end".into());
        }
        Box::new(JpegDecoder::new(input)?)
    };
    let (w, h) = decoder.dimensions();
    if u64::from(w) * u64::from(h) > 16_777_216 {
        return Ok(ExitCode::from(2));
    }
    let orientation = decoder.orientation()?;
    let profile = decoder.icc_profile()?;
    let mut image = DynamicImage::from_decoder(decoder)?;
    image.apply_orientation(orientation);
    let width = image.width();
    let mut pixels = image.into_rgba8().into_raw();
    if let Some(icc) = profile {
        let transform = ColorProfile::new_from_slice(&icc)?.create_transform_8bit(
            Layout::Rgba,
            &ColorProfile::new_srgb(),
            Layout::Rgba,
            Default::default(),
        )?;
        let mut out = vec![0; pixels.len()];
        transform.transform(&pixels, &mut out)?;
        pixels = out;
    }
    let mut stdout = io::stdout().lock();
    stdout.write_all(&width.to_le_bytes())?;
    stdout.write_all(&pixels)?;
    Ok(ExitCode::SUCCESS)
}

fn main() -> ExitCode {
    decode().unwrap_or(ExitCode::FAILURE)
}
