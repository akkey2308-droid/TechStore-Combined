"""Public address lookup with bounded requests and in-process caching."""
import json
import time
from urllib.request import Request, urlopen
from urllib.error import URLError
from threading import Lock
_cache = {}
_lock = Lock()


def lookup(version='v2', kind='p', code=None):
    if version not in ('v1', 'v2') or kind not in ('p', 'd') or (version == 'v2' and kind == 'd'):
        raise ValueError('Bộ địa chỉ không hợp lệ.')
    if code is not None and (not str(code).isdigit() or len(str(code)) > 6):
        raise ValueError('Mã địa chỉ không hợp lệ.')
    path = f'{kind}/{int(code)}?depth=2' if code is not None else 'p/'
    key = (version, path)
    with _lock:
        cached = _cache.get(key)
    if cached and time.monotonic() - cached[0] < 86400:
        return cached[1]
    try:
        req = Request(f'https://provinces.open-api.vn/api/{version}/{path}', headers={'User-Agent': 'TechStore/1.0'})
        with urlopen(req, timeout=8) as response:
            data = json.loads(response.read(2_000_000))
        with _lock:
            _cache[key] = (time.monotonic(), data)
        return data
    except (URLError, TimeoutError, OSError, ValueError) as exc:
        if cached:
            return cached[1]
        raise ValueError('Không tải được danh sách địa chỉ. Vui lòng thử lại sau.') from exc


def validate_address(data):
    if not isinstance(data, dict):
        raise ValueError('Vui lòng chọn địa chỉ giao hàng.')
    version = data.get('version', 'v2')
    province = lookup(version, 'p', data.get('province_code'))
    if not isinstance(province, dict):
        raise ValueError('Vui lòng chọn tỉnh/thành phố.')
    district = None
    if version == 'v1':
        district = next((d for d in province.get('districts', []) if str(d['code']) == str(data.get('district_code'))), None)
        if not district:
            raise ValueError('Quận/huyện không thuộc tỉnh đã chọn.')
        wards = lookup(version, 'd', district['code']).get('wards', [])
    else:
        wards = province.get('wards', [])
    ward = next((w for w in wards if str(w['code']) == str(data.get('ward_code'))), None)
    street = str(data.get('street', '')).strip()
    if not ward or not 5 <= len(street) <= 200:
        raise ValueError('Chọn phường/xã và nhập số nhà, tên đường đầy đủ.')
    result = {'version': version, 'province_code': province['code'], 'province': province['name'],
              'ward_code': ward['code'], 'ward': ward['name'], 'street': street}
    if district:
        result.update(district_code=district['code'], district=district['name'])
    result['formatted'] = ', '.join(filter(None, [street, ward['name'], result.get('district'), province['name']]))
    return result
