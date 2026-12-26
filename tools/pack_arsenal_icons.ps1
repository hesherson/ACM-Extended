# Place existing item cutouts in ACE's launcher and medical list slots.
# Run from the source tree with HEMTT on PATH. Inputs remain unpadded.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$work = New-Item -ItemType Directory -Path (Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid()))
function Export-ArsenalPicture($name, $destination, $width, $angle, $scale) {
    $source = Join-Path $PSScriptRoot "assets/arsenal/$name.paa"
    $decoded = Join-Path $work.FullName "$name.png"
    $canvas = Join-Path $work.FullName "$($name)_ca.png"
    $encoded = Join-Path $work.FullName "$($name)_ca.paa"
    hemtt utils paa convert $source $decoded
    if ($LASTEXITCODE) { throw "Couldn't decode $source" }
    $inputImage = [Drawing.Image]::FromFile($decoded)
    $atlas = [Drawing.Bitmap]::new($width, 256)
    $ctx = [Drawing.Graphics]::FromImage($atlas)
    try {
        $ctx.InterpolationMode = [Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
        $ctx.PixelOffsetMode = [Drawing.Drawing2D.PixelOffsetMode]::HighQuality
        $ctx.TranslateTransform($width/2, 128)
        $ctx.RotateTransform($angle)
        $ctx.ScaleTransform($scale, $scale)
        $ctx.DrawImage($inputImage, [int](-$inputImage.Width/2), [int](-$inputImage.Height/2), $inputImage.Width, $inputImage.Height)
        $atlas.Save($canvas, [Drawing.Imaging.ImageFormat]::Png)
    } finally {
        $ctx.Dispose()
        $atlas.Dispose()
        $inputImage.Dispose()
    }
    hemtt utils paa convert $canvas $encoded
    if ($LASTEXITCODE) { throw "Couldn't encode $canvas" }
    Copy-Item -LiteralPath $encoded -Destination (Join-Path $PSScriptRoot "../addons/$destination")
    Remove-Item -LiteralPath $decoded, $canvas, $encoded
}
Export-ArsenalPicture 'talon' 'acme_talon/data/talon_carry_bag_x_ca.paa' 512 90 .83
Export-ArsenalPicture 'cream' 'burns/ui/cream.paa' 256 -45 .59
Remove-Item -LiteralPath $work.FullName
