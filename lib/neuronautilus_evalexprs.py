import numpy as np
import nibabel as nib
import string
import os
import sys
import argparse

try:
    parser = argparse.ArgumentParser()
    parser.add_argument("-ex", help="expression")
    parser.add_argument("-o", help="output name")
    parser.add_argument("-vars", help="variables", nargs='+')

    args = parser.parse_args()
    exprs = args.ex
    variables = args.vars
    outname = args.o

    if not variables:
        raise ValueError("No input variables provided")

    alphabet = list(string.ascii_lowercase)
    context = {'np': np}

    # Load first image as reference
    ref_img = nib.load(variables[0])
    ref_affine = ref_img.affine
    ref_shape = ref_img.shape

    # Get array of each image and assign it to its respective variable
    for i, v in enumerate(variables):
        if i >= len(alphabet):
            raise ValueError("Too many variables (limit 26)")

        if not os.path.exists(v):
            raise FileNotFoundError(f"File not found: {v}")

        img = nib.load(v)
        if img.shape != ref_shape:
            print(f"Warning: Shape mismatch for {v} {img.shape} vs ref {ref_shape}", file=sys.stderr)

        context[alphabet[i]] = img.get_fdata()

    # Execute statement
    # Using eval for expressions like 'a + b'
    try:
        result = eval(exprs, {"__builtins__": None}, context)
    except Exception as e:
        print(f"Eval error: {e}", file=sys.stderr)
        sys.exit(1)

    if outname is None:
        odir = os.path.dirname(variables[0])
        outname = os.path.join(odir, 'result.nii.gz')

    if np.isscalar(result):
        print(f"Result: {result}")
        sys.exit(0)

    # Save
    # Handle boolean masks (convert to uint8)
    if result.dtype == bool:
        result = result.astype(np.uint8)

    nib.Nifti1Image(result, ref_affine).to_filename(outname)
    sys.exit(0)

except Exception as e:
    print(f"{e}", file=sys.stderr)
    sys.exit(1)
