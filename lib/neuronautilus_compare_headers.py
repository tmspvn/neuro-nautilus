import nibabel as nib
import os
import sys
import argparse
import pandas as pd
from tabulate import tabulate

def compare_headers(*args):
    """
    Print sequentially compare all combinations of couples of headers.
    INPUT: 2 or more images as str
    """
    list_df = []
    for im in args:
        try:
            img = nib.load(im)
            hdr = img.header
            # Convert header to dict.
            data = {k: str(hdr[k]) for k in hdr.keys()}

            # Add affine for comparison as well, as it is crucial
            affine = img.affine
            data['affine'] = str(affine).replace('\n', ' ')

            df = pd.DataFrame([data], index=[os.path.basename(im)])
            list_df.append(df)
        except Exception as e:
            print(f"Error loading {im}: {e}", file=sys.stderr)

    if not list_df:
        print("No valid headers loaded.")
        return

    # concat dataframes
    merged_df = pd.concat(list_df)

    # drop similar columns (keep only differences)
    # We transpose for better readability if there are many fields?
    # No, typically we want to see which image has what value for a specific field.
    # Rows: Images, Cols: Fields.

    # Filter columns where values are not unique
    df_cleaned = merged_df.loc[:, merged_df.nunique() > 1]

    if df_cleaned.empty:
        print("All headers are identical (for the fields present in all).")
        # Maybe print full header of first one?
        # print(tabulate(merged_df.T, headers='keys', tablefmt='heavy_outline'))
    else:
        # Transpose so fields are rows and images are columns?
        # Original script kept fields as columns.
        # If there are many fields differing, wide table is hard to read.
        # But let's stick to original behavior (fields as columns) but improve index.
        print(tabulate(df_cleaned, headers='keys', tablefmt='heavy_outline', showindex=True))

    print('\nFor field definitions: https://nifti.nimh.nih.gov/nifti-1/documentation/nifti1fields/')


if __name__ == "__main__":
    try:
        parser = argparse.ArgumentParser()
        parser.add_argument("-vars", help="variables", nargs='+')
        args = parser.parse_args()
        if args.vars:
            compare_headers(*args.vars)
        else:
            print("No files provided.")
        sys.exit(0)

    except Exception as e:
        print(f"{e}", file=sys.stderr)
        sys.exit(1)
