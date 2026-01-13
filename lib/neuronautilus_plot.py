import matplotlib.pyplot as plt
import nibabel as nib
import numpy as np
import argparse
import sys

def plot_ortho(img_path, out_path=None):
    try:
        img = nib.load(img_path)
        data = img.get_fdata()

        # If 4D, take middle volume
        if data.ndim == 4:
            data = data[..., data.shape[3]//2]

        shape = data.shape
        center = [s // 2 for s in shape]

        # Basic slicing. Orientation depends on the file.
        # Assuming standard RAS/LAS, these usually correspond to:
        # dim 0: Sagittal slices (viewing Y-Z plane)
        # dim 1: Coronal slices (viewing X-Z plane)
        # dim 2: Axial slices (viewing X-Y plane)

        slice_sag = np.rot90(data[center[0], :, :])
        slice_cor = np.rot90(data[:, center[1], :])
        slice_ax = np.rot90(data[:, :, center[2]])

        fig, axes = plt.subplots(1, 3, figsize=(15, 5))

        # Aspect ratio should match voxel size ratio
        # pixdim = img.header['pixdim'][1:4]
        # But for simple view, 'auto' or 'equal' is fine.

        axes[0].imshow(slice_sag, cmap='gray', origin='lower')
        axes[0].set_title(f'Sagittal (Slice {center[0]})')

        axes[1].imshow(slice_cor, cmap='gray', origin='lower')
        axes[1].set_title(f'Coronal (Slice {center[1]})')

        axes[2].imshow(slice_ax, cmap='gray', origin='lower')
        axes[2].set_title(f'Axial (Slice {center[2]})')

        for ax in axes:
            ax.axis('off')

        plt.tight_layout()

        if out_path:
            plt.savefig(out_path)
        else:
            plt.show()

    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Plot orthogonal views of a NIfTI image.")
    parser.add_argument("image", help="Input image")
    parser.add_argument("-o", "--output", help="Output filename (optional, if not set, shows plot)")
    args = parser.parse_args()

    plot_ortho(args.image, args.output)
