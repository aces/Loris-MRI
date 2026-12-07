#!/usr/bin/env python

import argparse
from pathlib import Path
from typing import cast

import mne.io
from loris_utils.cli import cli_int_argument, cli_path_argument
from mne.io.ctf import RawCTF

from loris_ephys_chunker.chunking import write_chunk_directory  # type: ignore


def load_channels(path: Path) -> RawCTF:
    return mne.io.read_raw_ctf(  # type: ignore
        path,
        preload=False,
        # CTF raw channel names can contain suffixes that causes them to mismatch their
        # corresponding `channels.tsv` entries, the following flag removes these suffixes.
        clean_names=True,
        verbose=False,
    )


def main():
    parser = argparse.ArgumentParser(
        description="Convert CTF MEG files (.ds directories) to chunks for browser based visualization.")
    parser.add_argument('files', metavar='FILE',
                        type=cli_path_argument(resolve=True, exists=True, readable=True, is_dir=True), nargs='+',
                        help="one or more CTF .ds directories to convert to a directory of chunks")
    parser.add_argument('--channel-index', '-i', type=cli_int_argument(min=0), default=0,
                        help="Starting index of the channels to process")
    parser.add_argument('--channel-count', '-c', type=cli_int_argument(min=1),
                        help="Number of channels to process")
    parser.add_argument('--chunk-size', '-s', type=cli_int_argument(min=2), default=5000,
                        help="1 dimensional chunk size")
    parser.add_argument('--downsamplings', '-r', type=cli_int_argument(min=0),
                        help="How many downsampling levels to write to disk starting from the coarsest level.")
    parser.add_argument('--destination', '-d', type=cli_path_argument(resolve=True, writable=True, is_dir=True),
                        help="optional destination for all the chunk directories")
    parser.add_argument('--prefix', '-p', type=str,
                        help="optional prefixing parent folder name each directory of chunks gets placed under")

    args = parser.parse_args()

    for path in args.files:
        raw_ctf = load_channels(path)
        channel_names = cast(list[str], raw_ctf.ch_names)  # type: ignore

        if args.channel_index >= len(channel_names):
            parser.error("Channel index exceeds the number of channels")

        print(f'Creating chunks for {path}')
        write_chunk_directory(
            path=path,
            raw=raw_ctf,
            from_channel_index=args.channel_index,
            from_channel_name=channel_names[args.channel_index],  # type: ignore
            channel_count=args.channel_count,
            chunk_size=args.chunk_size,
            downsamplings=args.downsamplings,
            destination=args.destination,
            prefix=args.prefix
        )


if __name__ == '__main__':
    main()
