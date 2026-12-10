#!/usr/bin/env python3
"""Check BOOT_SRAM vectors and the registered firmware image identity."""
import argparse
from pathlib import Path
import re
import struct

from component_manifest import (ROOT, check_image_identity, image_name, load_registry,
                                product_version_source, read_version)


def resolve_product(products, name):
    for product in products.values():
        prefix = product['image']
        if name == prefix + '.bin' or name.startswith(prefix + '-v'):
            return product
    # Keep local experiments supported by the image checker.
    messier = re.match(r'^Messier(Mod)?((?:Profile|Common|Stagger|Pipeline)+)-v', name)
    if messier:
        product = products['messier-mod' if messier[1] else 'messier']
        return dict(product, image=product['image'] + messier[2])
    for key in ('fv1-vm-fx', 'toy-piano-fv1'):
        product = products[key]
        if name.startswith(product['image'] + 'Local-v'):
            return dict(product, image=product['image'] + 'Local')
    raise ValueError(f'Unknown firmware image {name}')


def check_vectors(content):
    if not 8 <= len(content) <= 480 * 1024:
        raise ValueError('Image size outside the official BOOT_SRAM linker region')
    stack, reset = struct.unpack_from('<II', content)
    if not 0x20000000 < stack <= 0x20020000:
        raise ValueError(f'Unexpected DTCM stack: {stack:#x}')
    if not reset & 1:
        raise ValueError('Reset vector must select Thumb mode')
    if not 0x24000000 <= (reset & ~1) < 0x24000000 + len(content):
        raise ValueError('Reset vector outside SRAM image')
    return stack, reset


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', nargs='?', type=Path)
    parser.add_argument('--project', help='require the selected registry product')
    args = parser.parse_args()
    try:
        data = load_registry()
        products = data['products']
        if args.project or args.image is None:
            product = products[args.project or 'toy-piano']
        else:
            product = resolve_product(products, args.image.name)
        version = read_version(product_version_source(data, product))
        path = args.image or ROOT / product['directory'] / image_name(product, version)
        content = path.read_bytes()
        check_image_identity(product, version, path.name, content)
        stack, reset = check_vectors(content)
        if 'Profile' in product['image'] and product['image'].startswith('Messier'):
            if b'NEBULAE-PROFILE-BUILD=1\x00' not in content:
                raise ValueError('Profile image without its marker')
        print(f'PASS: v{version}, {len(content)} bytes, stack={stack:#010x}, '
              f'reset={reset:#010x}, BOOT_SRAM vectors')
    except (KeyError, OSError, ValueError) as error:
        parser.exit(1, f'Firmware check: {error}\n')


if __name__ == '__main__':
    main()
