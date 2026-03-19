import hashlib
import re
import sys
import cv2
import magic
import numpy as np
from PIL import Image, ImageStat, IptcImagePlugin
from PIL.ExifTags import TAGS
#from lib.fido.fido import Fido


IPTC_TAGS = {
    5: 'object name', 7: 'edit status', 8: 'editorial update', 10: 'urgency', 12: 'subject reference',
    15: 'category', 20: 'supplemental category', 22: 'fixture identifier', 25: 'keywords',
    26: 'content location code', 27: 'content location name', 30: 'release date', 35: 'release time',
    37: 'expiration date', 38: 'expiration time', 40: 'special instructions', 42: 'action advised',
    45: 'reference service', 47: 'reference date', 50: 'reference number', 55: 'date created',
    60: 'time created', 62: 'digital creation date', 63: 'digital creation time',
    65: 'originating program', 70: 'program version', 75: 'object cycle', 80: 'by-line',
    85: 'by-line title', 90: 'city', 92: 'sub-location', 95: 'province/state',
    100: 'country/primary location code', 101: 'country/primary location name',
    103: 'original transmission reference', 105: 'headline', 110: 'credit', 115: 'source',
    116: 'copyright notice', 118: 'contact', 120: 'caption/abstract', 121: 'local caption',
    122: 'writer/editor', 130: 'image type', 131: 'image orientation', 135: 'language identifier',
    200: 'custom1', 201: 'custom2', 202: 'custom3', 203: 'custom4', 204: 'custom5', 205: 'custom6',
    206: 'custom7', 207: 'custom8', 208: 'custom9', 209: 'custom10', 210: 'custom11',
    211: 'custom12', 212: 'custom13', 213: 'custom14', 214: 'custom15', 215: 'custom16',
    216: 'custom17', 217: 'custom18', 218: 'custom19', 219: 'custom20'
}

def _decode_image_from_buffer(img, flags=cv2.IMREAD_COLOR):
    """Liest ein bytes-/file-ähnliches Objekt als OpenCV-Bild ein."""
    img.seek(0)
    file_bytes = np.asarray(bytearray(img.read()), dtype=np.uint8)
    decoded = cv2.imdecode(file_bytes, flags)
    if decoded is None:
        raise ValueError("Image buffer konnte nicht dekodiert werden")
    return decoded


def get_file_size(img):
    return sys.getsizeof(img)

def get_size_of_img(img):
    """IMG: IO Streamt"""
    img= Image.open(img)
    width, height = img.size
    return {"height":height, "width":width}


def get_mimetype(img):
    img.seek(0)
    img_buffer = img.read(1024)
    mime = magic.from_buffer(img_buffer, mime=True)
    mimefull = magic.from_buffer(img_buffer, mime=False)

    return {"Mime-Type": mime, "Mime-Type-Full": mimefull}


def extract_exif_data(img):
    img.seek(0)
    img = Image.open(img)
    img.load()
    exifdata = img.getexif()
    output = {}

    for tag_id in exifdata:
        tag = TAGS.get(tag_id, tag_id)
        data = exifdata.get(tag_id)
        if isinstance(data, bytes):
            try:
                data = data.decode()
            except: data=None

        output.update({tag: data})

    return output

def bytes_to_readable(num, suffix="B"):
    """Konvertiert Bytes in ein Menschenlesbares Format"""
    for unit in ["", "Ki", "Mi", "Gi", "Ti", "Pi", "Ei", "Zi"]:
        if abs(num) < 1024.0:
            return f"{num:3.1f} {unit}{suffix}"
        num /= 1024.0
    return f"{num:.1f}Yi{suffix}"



def extract_iptc_data(img, alletags=None):
    img.seek(0)
    img = Image.open(img)
    img.load()

    iptc_info = IptcImagePlugin.getiptcinfo(img)

    out = {}

    if iptc_info:
        for k, v in iptc_info.items():
            tmp_tag = ""
            tmp_value = ""

            tmp_tag = IPTC_TAGS.get(k[1])

            if tmp_tag:
                tmp_value = iptc_info.get(k).decode(errors="ignore")
                out.update({tmp_tag: tmp_value})

    return out


def extract_xmp_data(img):
    img.seek(0)
    img = Image.open(img)
    img.load()
    try:
        xmpdata = img.getxmp()
    except:
        xmpdata = {}
    if xmpdata.get("xmpmeta"):
        return xmpdata.get("xmpmeta")
    return {}


def get_color_spectrum(img, thumb_size=40, MSE_cutoff=22, adjust_color_bias=True):
    img.seek(0)
    img = Image.open(img)
    img.load()
    bands = img.getbands()
    if bands == ('R', 'G', 'B') or bands == ('R', 'G', 'B', 'A'):
        thumb = img.resize((thumb_size, thumb_size))
        SSE, bias = 0, [0, 0, 0]
        if adjust_color_bias:
            bias = ImageStat.Stat(thumb).mean[:3]
            bias = [b - sum(bias) / 3 for b in bias]
        for pixel in thumb.getdata():
            mu = sum(pixel) / 3
            SSE += sum((pixel[i] - mu - bias[i]) * (pixel[i] - mu - bias[i]) for i in [0, 1, 2])
        MSE = float(SSE) / (thumb_size * thumb_size)

        if MSE <= MSE_cutoff:
            return {"spectrum": "grayscale"}
        return {"spectrum": "color"}
    elif len(bands) == 1:
        return {"spectrum": "black and white"}
    return {"spectrum": "unknown"}


def variance_of_laplacian(image):
    return cv2.Laplacian(image, cv2.CV_64F).var()


def detect_blurryness(img, threshhold=100, give_focus_measure_back=False):
    img.seek(0)
    file_bytes = np.asarray(bytearray(img.read()), dtype=np.uint8)
    file_bytes = cv2.imdecode(file_bytes, cv2.COLOR_BGR2RGB)
    gray = cv2.cvtColor(file_bytes, cv2.COLOR_BGR2GRAY)
    fm = variance_of_laplacian(gray)
    back = {"blurry": None}
    if fm < threshhold:
        back["blurry"] = True
    if give_focus_measure_back:
        back.update({"focus_measure": fm})

    return back

def detect_alignment_by_pixel(measurements:dict):
    """Receive dict from get_size_of_img()
    {"height":height, "width":width}"""
    back={"alignment":"horizontal"}
    if measurements.get("height") and measurements.get("width"): #Prüfe ob im übergebene Dict die nötigen Einträge sind
        if isinstance(measurements.get("height"),int) and isinstance(measurements.get("width"),int): #Prüfe ob übergebenes Dict Zahlen enthält
            if measurements.get("height")>measurements.get("width"):back["alignment"]="vertical"
            if measurements.get("height")<measurements.get("width"):back["alignment"]="horizontal"
            if measurements.get("height")==measurements.get("width"):back["alignment"]="square"
        else: back=None
    else: back=None
    
    return back


def is_empty_page_check(img, focus_threshold=5, color_threshold=1):
    img.seek(0)
    file_bytes = np.asarray(bytearray(img.read()), dtype=np.uint8)
    file_bytes = cv2.imdecode(file_bytes, cv2.COLOR_BGR2RGB)
    gray = cv2.cvtColor(file_bytes, cv2.COLOR_BGR2GRAY)

    focus_measure = variance_of_laplacian(gray)
    stddev = float(np.std(gray))

    return {
        "empty_page": bool(focus_measure < focus_threshold and stddev < color_threshold),
        "focus_measure": focus_measure,
        "stddev": stddev,
    }


def calculate_hashes(testimg):
    BUF_SIZE = 65536

    md5 = hashlib.md5()
    sha1 = hashlib.sha1()
    sha224 = hashlib.sha224()
    sha256 = hashlib.sha256()
    sha384 = hashlib.sha384()
    sha512 = hashlib.sha512()
    blake2b = hashlib.blake2b()
    blake2s = hashlib.blake2s()
    sha3_224 = hashlib.sha3_224()
    sha3_256 = hashlib.sha3_256()
    sha3_384 = hashlib.sha3_384()
    sha3_512 = hashlib.sha3_512()
    shake_128 = hashlib.shake_128()
    shake_256 = hashlib.shake_256()

    testimg.seek(0)

    while testimg:
        data = testimg.read(BUF_SIZE)
        if not data:
            break
        md5.update(data)
        sha1.update(data)
        sha224.update(data)
        sha256.update(data)
        sha384.update(data)
        sha512.update(data)
        blake2b.update(data)
        blake2s.update(data)
        sha3_224.update(data)
        sha3_256.update(data)
        sha3_384.update(data)
        sha3_512.update(data)
        shake_128.update(data)
        shake_256.update(data)

    return {
        "MD5": md5.hexdigest(), "SHA1": sha1.hexdigest(), "SHA224": sha224.hexdigest(),
        "SHA256": sha256.hexdigest(), "SHA384": sha384.hexdigest(), "SHA512": sha512.hexdigest(),
        "BLAKE2B": blake2b.hexdigest(), "BLAKE2S": blake2s.hexdigest(),
        "SHA3 224": sha3_224.hexdigest(), "SHA3 256": sha3_256.hexdigest(),
        "SHA3 384": sha3_384.hexdigest(), "SHA3 512": sha3_512.hexdigest(),
        "SHAKE128": shake_128.hexdigest(32), "SHAKE256": shake_256.hexdigest(32)
    }

def get_color_spectrum(img, thumb_size=40, MSE_cutoff=22, adjust_color_bias=True):
    """Entscheide ob SW oder Farbig"""
    img.seek(0)
    img= Image.open(img)
    img.load()
    bands = img.getbands()
    if bands == ('R','G','B') or bands== ('R','G','B','A'):
        thumb = img.resize((thumb_size,thumb_size))
        SSE, bias = 0, [0,0,0]
        if adjust_color_bias:
            bias = ImageStat.Stat(thumb).mean[:3]
            bias = [b - sum(bias)/3 for b in bias ]
        for pixel in thumb.getdata():
            mu = sum(pixel)/3
            SSE += sum((pixel[i] - mu - bias[i])*(pixel[i] - mu - bias[i]) for i in [0,1,2])
        MSE = float(SSE)/(thumb_size*thumb_size)
        
        if MSE <= MSE_cutoff:
            return {"color_spectrum":"grayscale"}
        else:
            return {"color_spectrum":"color"}
        #print("(MSE=",MSE,")") Reutrn MSE if wnated
    elif len(bands)==1:
        return {"color_spectrum":"black and white"}        
        #print("Black and white", bands)
    else:
        return {"color_spectrum":"unknown"}
        #print("Don't know...", bands)

def get_color_mode(img):
    img=Image.open(img)
    return({"color_mode": img.mode})

def get_page_count(img):
    img = Image.open(img)
    return {"page_count": img.n_frames} if (hasattr(img, 'page_count')) else {"page_count":1}  


def filename_matches_regex(pattern, filename):
    return bool(re.search(pattern, filename))


def calculate_phash_from_bitstream(image_bitstream, hash_size=8, highfreq_factor=4):
    """Berechnet einen Perceptual Hash (pHash) für einen Bild-Bitstream.

    Args:
        image_bitstream: Bytes oder ein file-like Objekt (z. B. UploadedFile/BytesIO).
        hash_size: Größe der pHash-Matrix (8 => 64 Bit Hash).
        highfreq_factor: Faktor für das DCT-Arbeitsbild (Standard: 32x32 bei hash_size=8).

    Returns:
        Dict mit pHash als Bitstring und Hex-Repräsentation.
    """
    if hash_size <= 0:
        raise ValueError("hash_size muss größer als 0 sein.")

    if highfreq_factor <= 0:
        raise ValueError("highfreq_factor muss größer als 0 sein.")

    if hasattr(image_bitstream, "seek") and hasattr(image_bitstream, "read"):
        image_bitstream.seek(0)
        image_bytes = image_bitstream.read()
        image_bitstream.seek(0)
    elif isinstance(image_bitstream, (bytes, bytearray)):
        image_bytes = bytes(image_bitstream)
    else:
        raise TypeError("image_bitstream muss bytes, bytearray oder file-like sein.")

    file_bytes = np.frombuffer(image_bytes, dtype=np.uint8)
    gray_image = cv2.imdecode(file_bytes, cv2.IMREAD_GRAYSCALE)

    if gray_image is None:
        raise ValueError("Bitstream konnte nicht als Bild dekodiert werden.")

    resized_size = hash_size * highfreq_factor
    resized_image = cv2.resize(gray_image, (resized_size, resized_size), interpolation=cv2.INTER_AREA)

    dct = cv2.dct(np.float32(resized_image))
    dct_low_frequency = dct[:hash_size, :hash_size]

    dct_flattened = dct_low_frequency.flatten()
    dct_median = np.median(dct_flattened[1:])
    phash_bits = ''.join('1' if value > dct_median else '0' for value in dct_flattened)
    phash_hex = f"{int(phash_bits, 2):0{hash_size * hash_size // 4}x}"

    return {
        "hash_size": hash_size,
        "bit_length": hash_size * hash_size,
        "phash_bits": phash_bits,
        "phash_hex": phash_hex,
    }


def compare_phashes_similarity(*phashes):
    """Vergleicht zwei oder mehr pHashes und berechnet Ähnlichkeit in [0, 1].

    Args:
        *phashes: pHashes als Bitstring, Hex-String oder Dict mit ``phash_bits``.

    Returns:
        Dict mit Paarvergleichen und optionalem Durchschnittswert.
    """
    if len(phashes) < 2:
        raise ValueError("Es müssen mindestens zwei pHashes übergeben werden.")

    normalized_hashes = []

    for phash in phashes:
        if isinstance(phash, dict):
            if "phash_bits" in phash:
                phash_value = phash["phash_bits"]
            elif "phash_hex" in phash:
                phash_value = phash["phash_hex"]
            else:
                raise ValueError("Dictionary muss 'phash_bits' oder 'phash_hex' enthalten.")
        else:
            phash_value = phash

        if not isinstance(phash_value, str):
            raise TypeError("pHash muss als String oder Dict übergeben werden.")

        if set(phash_value).issubset({'0', '1'}):
            normalized_hashes.append(phash_value)
            continue

        hex_length = len(phash_value)
        bit_length = hex_length * 4
        normalized_hashes.append(bin(int(phash_value, 16))[2:].zfill(bit_length))

    reference_length = len(normalized_hashes[0])
    if any(len(hash_bits) != reference_length for hash_bits in normalized_hashes):
        raise ValueError("Alle pHashes müssen die gleiche Länge haben.")

    comparisons = []
    similarities = []

    for first_index in range(len(normalized_hashes)):
        for second_index in range(first_index + 1, len(normalized_hashes)):
            first_hash = normalized_hashes[first_index]
            second_hash = normalized_hashes[second_index]
            hamming_distance = sum(bit_a != bit_b for bit_a, bit_b in zip(first_hash, second_hash))
            similarity = 1 - (hamming_distance / reference_length)

            comparisons.append({
                "pair": [first_index, second_index],
                "hamming_distance": hamming_distance,
                "similarity": round(similarity, 6),
            })
            similarities.append(similarity)

    result = {
        "bit_length": reference_length,
        "pairwise": comparisons,
    }

    if len(similarities) == 1:
        result["similarity"] = round(similarities[0], 6)
    else:
        result["average_similarity"] = round(float(np.mean(similarities)), 6)

    return result


def estimate_noise_level(img):
    """Schätzt Luminanz- und Chrominanzrauschen per Hochfrequenz-Residual."""
    image = _decode_image_from_buffer(img, flags=cv2.IMREAD_COLOR)
    ycrcb = cv2.cvtColor(image, cv2.COLOR_BGR2YCrCb).astype(np.float32)
    denoised = cv2.bilateralFilter(ycrcb, d=5, sigmaColor=40, sigmaSpace=20)
    residual = ycrcb - denoised

    lum_noise = float(np.std(residual[:, :, 0]))
    chroma_noise = float(np.mean([np.std(residual[:, :, 1]), np.std(residual[:, :, 2])]))

    return {
        "luminance_noise": lum_noise,
        "chrominance_noise": chroma_noise,
        "noise_score": float((lum_noise + chroma_noise) / 2.0),
    }

def detect_keystone_distortion(img, distortion_threshold=0.08):
    """Erkennt perspektivische Verzerrung (Keystone/Trapez) auf Seiten."""
    image = _decode_image_from_buffer(img, flags=cv2.IMREAD_COLOR)
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    blur = cv2.GaussianBlur(gray, (5, 5), 0)
    edges = cv2.Canny(blur, 75, 200)

    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return {"keystone_detected": False, "keystone_score": 0.0}

    contour = max(contours, key=cv2.contourArea)
    peri = cv2.arcLength(contour, True)
    approx = cv2.approxPolyDP(contour, 0.02 * peri, True)

    if len(approx) != 4:
        rect = cv2.minAreaRect(contour)
        box = cv2.boxPoints(rect)
        quad = np.array(box, dtype=np.float32)
    else:
        quad = approx.reshape(4, 2).astype(np.float32)

    ordered = quad[np.argsort(quad[:, 1])]
    top = ordered[:2][np.argsort(ordered[:2, 0])]
    bottom = ordered[2:][np.argsort(ordered[2:, 0])]

    top_width = np.linalg.norm(top[1] - top[0])
    bottom_width = np.linalg.norm(bottom[1] - bottom[0])

    denom = max(top_width, bottom_width, 1e-6)
    score = abs(top_width - bottom_width) / denom

    return {
        "keystone_detected": bool(score >= distortion_threshold),
        "keystone_score": float(score),
        "top_width": float(top_width),
        "bottom_width": float(bottom_width),
    }


def is_image_openable(img):
    try:
        with Image.open(img) as img:
            img.verify() # Verifies file integrity without decoding
        return {"openable":True}
    except Exception:
        return {"openable":False}
