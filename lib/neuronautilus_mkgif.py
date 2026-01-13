import imageio
import numpy as np
import nibabel as nib
from scipy.ndimage import zoom
import matplotlib.pyplot as plt
import argparse
import sys
import ast

def mkgif(img, path=False, view=0, slice4d=False, rotate=False, rotaxes=(1, 2), flip=False, rewind=True, winsorize=[1, 98],
          timebar=True, crosshair=False, scale=2, cmap=False, crop=True, vol_wise_norm=False, fps=60, concat_along=1):
    """
    :param img: image filepath, nibNifti1Image or ndarray
    :param path: string, filename to save the .gif. if False use input filename. [default=False]
    :param view: string or bool, specify type of view to plot: 'sagittal' or 0 [Default], 'coronal' or 1, 'axial'or 2
    :param rewind: bool, repeat the animation backwards. [default:=True]
    :param winsorize: list, winsorize image intensities to remove extreame values. [default:=[1,98]]
    :param rotaxes: tuple, axis along which rotate the image. [default=(1, 2)]
    :param rotate: int [1:3], int*90-degree rotation counter-clockwise. [default=False]
    :param slice4d: int: index where to slice chosen view in 4D image. [default=False -> img.shape[1]//2]
    :param timebar: bool, print timebar at the bottom [default=True]
    :param flip: int, axis to flip [default=False]
    :param crosshair: list [x, y], print crosshair at coordinates. [default=False]
    :param scale: int, factor to linear interpolate the input, time dimension is not interpolated. [default=2]
    :param cmap: str, add matplotlib cmap to image, eg: 'jet'. [default=2]
    :param crop: bool, crop air from image. [default=True]
    :param vol_wise_norm: normalize image volume-wise, only if timeseries. [default=False]
    :param fps: int, frame per second. Max 60. [default=60]
    :param concat_along: concatenate multiple images along a specific axis. [default=1]
    return file path
    """
    # Iterates through the first axis, collapses the last if ndim ==4
    # [ax0, ax1, ax2, ax3] == [Sagittal, Coronal, Axial, time] == [X, Y, Z, T]
    if not isinstance(img, list):
        imgsl = [img]
    else:
        imgsl = img

    toconcat = []
    for img in imgsl:
        inputimg = None
        if isinstance(img, str):
            inputimg = img
            img = nib.load(img).get_fdata()
        elif isinstance(img, nib.nifti1.Nifti1Image):
            inputimg = img.get_filename()
            img = img.get_fdata()
        elif isinstance(img, np.ndarray):
            if not path:
                raise IsADirectoryError("ERROR: when using a ndarray you must specify an output filename")
            img = img

        # Handle case where get_filename() returns None or empty
        if not path and isinstance(inputimg, str):
             # path is derived from inputimg later
             pass
        elif not path:
             # Fallback if we can't derive name
             path = "output.gif"


        # Crop air areas
        if crop:
            if img.ndim == 4:
                xv, yv, zv = np.nansum(img, axis=(1, 2, 3)) > 0, \
                             np.nansum(img, axis=(0, 2, 3)) > 0, \
                             np.nansum(img, axis=(0, 1, 3)) > 0
                img = img[xv, :, :, :]
                img = img[:, yv, :, :]
                img = img[:, :, zv, :]
            else:
                xv, yv, zv = np.nansum(img, axis=(1, 2)) > 0, \
                             np.nansum(img, axis=(0, 2)) > 0, \
                             np.nansum(img, axis=(0, 1)) > 0
                img = img[xv, :, :]
                img = img[:, yv, :]
                img = img[:, :, zv]

        viewsstr = {'sagittal': 0, 'coronal': 1, 'axial': 2}
        views = {0: [0, 1, 2], 1: [2, 0, 1], 2: [1, 2, 0]}  # move first the dimension to slice for chosen view
        if isinstance(view, str):
            view = viewsstr.get(view, 0) # default to 0 if key error

        # Ensure view is int
        view = int(view)

        if img.ndim == 4:
            img = np.moveaxis(img, [0, 1, 2, 3], views[view] + [3])
        else:
            img = np.moveaxis(img, [0, 1, 2], views[view])

        if rotate:
            img = np.rot90(img, k=rotate, axes=rotaxes)  # Rotate along 2nd and 3rd axis by default

        if img.ndim == 4:
            img = np.moveaxis(img, 3, 0)  # push 4th dim (time) first since imageio iterates the first
            if isinstance(slice4d, bool) or slice4d is None:  # Then slice 2nd dimension to allow 3D animation
                img = img[:, img.shape[1] // 2, :, :]
            else:
                img = img[:, int(slice4d), :, :]

        # Winsorize and normalize intensities for plot
        Lpcl, Hpcl = np.nanpercentile(img, winsorize[0]), np.nanpercentile(img, winsorize[1])
        img = np.clip(img, Lpcl, Hpcl)

        if vol_wise_norm:  # normalize volume-wise
            max_vals = np.nanmax(img, axis=(1, 2), keepdims=True)
            # Avoid division by zero
            max_vals[max_vals == 0] = 1
            img = img * 255.0 / max_vals
        else:
            max_val = np.nanmax(img)
            if max_val == 0: max_val = 1
            img = img * 255.0 / max_val

        if not isinstance(flip, bool):
            img = np.flip(img, axis=flip)  # flip a dim if needed

        if not isinstance(scale, bool) and scale != 1:  # interpol view but no time
             # Vectorized zoom is hard because it changes shape.
             # scipy.ndimage.zoom doesn't support batching well for 2D zoom on 3D array?
             # It does support zoom factors for each axis.
             # We want to zoom axis 1 and 2, but keep axis 0 (time) same.
             img = zoom(img, (1, scale, scale), order=1)
        else:
            scale = 1  # no interpol

        # timebar
        if timebar:
            tres = img.shape[2] / img.shape[0]
            it = 0
            for i in range(img.shape[0]):
                it += tres
                # [i, H-1, 0:it]
                img[i, img.shape[1] - 1, 0:int(it)] = 255

        # crosshair
        if isinstance(crosshair, list):
            # Scale crosshair coords
            ch_x = int(crosshair[0] * scale)
            ch_y = int(crosshair[1] * scale)

            # Bounds check
            if 0 <= ch_x < img.shape[1] and 0 <= ch_y < img.shape[2]:
                xmask, ymask = np.zeros_like(img, dtype=bool), np.zeros_like(img, dtype=bool)
                xmask[:, ch_x, :] = True
                ymask[:, :, ch_y] = True
                mask = np.logical_xor(xmask, ymask)
                img[mask] = 255

        # repeat the animation backwards
        if rewind:
            img = np.concatenate([img, np.flip(img, axis=0)], axis=0)

        # set cmap
        if cmap and cmap != 'False':
            try:
                cmap_obj = plt.get_cmap(cmap)
                img_float = img.astype(np.float32) / 255.0  # now in [0,1]
                colored = cmap_obj(img_float)
                colored = (colored[..., :3] * 255).astype(np.uint8)
                img = colored
            except Exception as e:
                print(f"Warning: Could not apply colormap {cmap}: {e}", file=sys.stderr)
                img = img.astype(np.uint8)
        else:
            img = img.astype(np.uint8)

        # store
        toconcat += [img]

    # set outputpath if not specified
    if not path and isinstance(inputimg, str):
        path = inputimg.replace('.nii.gz', '.gif').replace('.nii', '.gif')
    elif not path:
        path = "output.gif"

    # concatenate images to plot
    img = np.concatenate(toconcat, axis=concat_along)
    # write gif
    try:
        imageio.mimwrite(path, img, fps=fps)
    except Exception as e:
        # Fallback for some imageio versions or errors
         imageio.mimsave(path, img, fps=fps)

    return path

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Create GIF from NIfTI image.")
    parser.add_argument("images", nargs='+', help="Input NIfTI images")
    parser.add_argument("-o", "--output", help="Output GIF path")
    parser.add_argument("--view", default="sagittal", help="View: sagittal, coronal, axial")
    parser.add_argument("--slice4d", default="False", help="Slice index for 4D (int or False)")
    parser.add_argument("--rotate", type=int, default=0, help="Rotation factor")
    parser.add_argument("--rotaxes", default="(1, 2)", help="Rotation axes tuple")
    parser.add_argument("--flip", default="False", help="Flip axis")
    parser.add_argument("--rewind", default="True", help="Rewind animation")
    parser.add_argument("--winsorize", default="[1, 98]", help="Winsorize limits")
    parser.add_argument("--timebar", default="True", help="Show timebar")
    parser.add_argument("--crosshair", default="False", help="Crosshair coords (list)")
    parser.add_argument("--scale", type=int, default=2, help="Scale factor")
    parser.add_argument("--cmap", default="False", help="Colormap")
    parser.add_argument("--crop", default="True", help="Crop air")
    parser.add_argument("--vol_wise_norm", default="False", help="Volume-wise normalization")
    parser.add_argument("--fps", type=int, default=60, help="Frames per second")
    parser.add_argument("--concat_along", type=int, default=1, help="Concatenation axis")

    args = parser.parse_args()

    # Helper to parse boolean/list strings
    def parse_arg(val):
        if val == 'False': return False
        if val == 'True': return True
        try:
            return ast.literal_eval(val)
        except:
            return val

    try:
        mkgif(
            args.images,
            path=args.output,
            view=args.view,
            slice4d=parse_arg(args.slice4d),
            rotate=args.rotate,
            rotaxes=parse_arg(args.rotaxes),
            flip=parse_arg(args.flip),
            rewind=parse_arg(args.rewind),
            winsorize=parse_arg(args.winsorize),
            timebar=parse_arg(args.timebar),
            crosshair=parse_arg(args.crosshair),
            scale=args.scale,
            cmap=args.cmap,
            crop=parse_arg(args.crop),
            vol_wise_norm=parse_arg(args.vol_wise_norm),
            fps=args.fps,
            concat_along=args.concat_along
        )
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
