#!/usr/bin/env bash
#
# process files - to be run after: ma_tools row
#
# NOTE: this is now also built into ma_tools: "ma_tools row <prefix>"
# archives the files, takes the new name from the row itself (no
# clipboard needed) and guides through pasting the archive filename
# and the HTML snippet. pf.sh remains usable as a standalone tool.
#
# use: pf <file-prefix>
#
# a) rename all files with given prefix with prefix in clipboard
# b) if more than one file
#    create zip-file from those files
# c) copy (zip-)file to Dropbox/RoA Pressearchiv and Medienarchiv/archive
# d) remove files with new prefix from work area
#
# workdir: working directory where the files are kept
# dest1dir: remote archive (Dropbox)
# dest2dir: local archive directory
dest1dir='/home/wilfried/Dropbox/RoA Pressearchiv/'
dest2dir='/mnt/data_1/lts/activities/RoA/D/Medienarchiv/archive/'
#
if [ $# -ne 1 ]; then
#	need exactly one parameter
	echo "usage: pf <path/common-file-prefix>"
	exit 1
else
	src_dir=$(dirname "${1}")
	src_path=$1
	set -- `xclip -o -selection clipboard`
	if [ $# -ne 1 ]; then
		echo "content of clipboard must be a single string w/o blanks"
		exit 11
	fi
	if [ "$src_dir" = "." ]; then
		dst_path=$1
	else
		dst_path=$src_dir/$1
	fi
	read -p "process $src_path*.*"$'\nto     \t'"$dst_path*.* ?"$'\n[y|N] ' -n 1
	printf "\n"
	if [[ $REPLY != [Yy] ]]; then
    	exit 2
    fi
fi
#
# loop over all files and rename them
# make sure loop terminates correctly when there is no such file
#
renamed=()
shopt -s nullglob
for file in "$src_path"*.*; do
	suffix=${file#"$src_path"}
	mv -vin "$file" "$dst_path$suffix" || exit 3
	renamed+=("$dst_path$suffix")
done
shopt -u nullglob
n=${#renamed[@]}
#
# only files created by this run are removed: the renamed files
# and (if more than one file) the zip-file
#
if [ $n -eq 0 ]; then
	echo "No such files: $src_path*.*"
	exit 12
elif [ $n -gt 1 ]; then
	zip -j "$dst_path".zip "${renamed[@]}" || exit 4
	cp "$dst_path".zip "$dest1dir" || exit 5
	cp "$dst_path".zip "$dest2dir" || exit 6
	rm -- "${renamed[@]}" "$dst_path".zip || exit 7
	fn="$(basename -- "$dst_path")"
	echo "$fn.zip" | xclip -selection clipboard
	echo "ZIP-File $dst_path.zip created and archived!"
else
	dst_file=${renamed[0]}
	cp "$dst_file" "$dest1dir" || exit 8
	cp "$dst_file" "$dest2dir" || exit 9
	rm -- "$dst_file" || exit 10
	fn="$(basename -- "$dst_file")"
	echo "$fn" | xclip -selection clipboard
	echo "Single file $dst_file archived!"
fi
