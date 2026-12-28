# Label Printer: how it works and how to use it

Version 1.0.1

## What it is

A web page for designing labels, served by one Ubuntu computer that has the Dymo plugged in. Any computer or phone on the home network opens the page, designs a label and prints it. Nothing needs the internet once it's installed.

It's a web page and not a Linux app, because a page works on every device in the house with nothing to install on them.

## Using it

1. **Pick what's in the printer.** Tap the card with the label's name. Search by part number, name or size, switch to D1 tape, or enter a custom size. The 450 Duo can't tell which roll is loaded, so the page asks before it prints on something different from last time.
2. **Type.** The label is drawn on a cutting mat where each square is one inch, so you can judge the real size. The dashed line is the area the printer can reach.
3. **Adjust.**
   - **Fit** makes the text as big as the label allows. With two or more texts, Small, Normal and Big set how they compare with each other. **Set size** fixes it in points.
   - **Break long lines to fit** lets long text wrap.
   - **Turn** rotates the design a quarter turn.
   - Drag anything on the label to move it. **Put back** undoes that.
4. **Add a QR code or barcode**, and choose which side of the text it goes on.
5. **Print.** Set the number of copies first. **Practice** shows what would come out, without using a label.

If something won't fit, it turns red and a message says so. Red parts don't print, and the page asks before printing anyway.

Labels that come in twos or fours on the roll can carry the same text on each, or different text.

**Save** keeps a design on the computer that runs the app, so every device sees it.

## Installing

1. Unpack the package: `tar xzf label-printer-1.0.1.tar.gz`
2. Plug in the Dymo and switch it on.
3. Run `sudo bash label-printer-1.0.1/install.sh`
4. Open the address it prints.

The installer adds what it needs from Ubuntu (CUPS, Dymo's driver, Pillow), copies the app to `/opt/label-printer`, makes it start with the computer, checks that it answers, and adds the printer. It uses port 8420, or the next free port if something has that one.

**Updating:** unpack the new package and run its `install.sh`. Your labels, port and settings stay.

**If the Dymo was off or unplugged:** run `sudo bash /opt/label-printer/app/add-printer.sh`

**First print:** choose the label that's loaded, type a word and press Print. If it lands off center, use the shift boxes in Settings.

## The two sides of the printer

| | Label side | Tape side |
|---|---|---|
| Driver's name for it | DYMO LabelWriter 450 DUO Label | DYMO LabelWriter 450 DUO Tape |
| How it prints | Heat on heat-sensitive paper | Heat through a D1 cassette |
| Resolution | 300 dots per inch | 180 dots per inch |
| Print head | 672 dots, 2.24 inches | 128 dots, 0.71 inch |
| Widest media | 2-7/16 inches | 24 mm |
| Cuts | You tear it off | Cuts by itself |

Ubuntu shows them as two printers, `Dymo_Label` and `Dymo_Tape`. The app sends each design to the right one.

**Printable height on tape** is less than its width: 5 mm on 6 mm tape, 7 on 9, 9 on 12, 14 on 19, and 18 on 24.

**Tape wastes a little at each end.** The driver always feeds 75 blank dots (about 3/8 inch) at both ends, and won't print a stretch shorter than 133 dots. So the shortest tape label is about 1-9/16 inches.

## Why the print matches the preview

The computer draws each design once, as dots at the printer's own resolution. The page shows that drawing. When you press Print, the same dots are wrapped in CUPS raster, the format Dymo's driver takes directly, so no other program gets to rescale them.

The practice printer goes one step further: it runs the dots through Dymo's real driver, reads the printer commands that come out, and draws what the print head would burn.

## Where things are kept

| What | Where |
|---|---|
| The app | `/opt/label-printer/app` |
| Saved labels and settings | `/var/lib/label-printer` |
| Port and folders | `/etc/label-printer.conf` |

**Saved labels live on the computer that runs the app, not in Google Drive.** Printing has to work with no internet, so Drive can't be the only copy. There are two ways to get a copy into Drive:

- **By hand:** Settings, Download a backup. The one file holds every label, and Restore a backup reads it on any box.
- **Automatically:** install with `--backup-dir /a/folder`. Each save rewrites `label-printer-backup.json` there. If that folder is one that something already syncs to Drive, the copy goes up whenever there's internet. The app doesn't sign in to Google or upload anything itself.

If several computers run the app, each keeps its own labels. Restoring adds what's missing and keeps the newer copy of anything that's on both. It never deletes.

## Decisions worth knowing

- **No password.** It's meant for a home network. Other websites can't trigger prints through your browser, but anyone on the network can. Don't open its port to the internet.
- **It runs under your own login, not as root,** so the backup folder can be one of yours.
- **Barcodes use the normal 300 dpi mode.** The driver has a slower graphics mode that expects twice as many lines. The normal mode keeps one preview dot equal to one printed dot.
- **A failed job is dropped, not left blocking the printer.** If the Dymo is off, the job waits and the page says so, with a button to cancel.
- **The driver** comes from Ubuntu's `printer-driver-dymo`. CUPS warns that this older kind of driver will go away in some future version. It works in Ubuntu 24.04 and 26.04.

## What was tested, and what wasn't

Tested:

- All 75 labels and 56 tapes, through Dymo's real driver. The dots that came out matched the preview exactly, for two copies of each.
- Printing through real CUPS queues for both sides, with the bytes captured and compared.
- 300 random designs, to check that Fit really fits.
- QR codes and barcodes, read back with a scanner program.
- Installing from the packed file on clean copies of Ubuntu 24.04 and 26.04, then updating, printing with the printer missing, and removing.
- Every button on the page, in jsdom, which runs the page's script but isn't a browser. The layout was checked with a separate drawing tool at phone and desktop sizes.

Not tested:

- **A real Dymo.** Print position, darkness, the cutter, and the "out of labels" message still need a real print.
- **A real browser,** so Chrome, Safari and touch dragging on a phone are untried.
- **A full restart** of a real Ubuntu computer. The test copies of Ubuntu had a stand-in for the part that starts services.
- **The gaps on labels with several parts.** Dymo doesn't publish them, so they're worked out from the label sizes. The page says so on those labels.

## If something goes wrong

| What you see | What to do |
|---|---|
| "No Dymo set up yet" | Plug it in, switch it on, run `add-printer.sh` as above |
| "The printer isn't answering" | Check its power and cable. The job prints when it comes back. |
| The page won't open from a phone | Check it's on the home Wi-Fi. If Ubuntu's firewall is on: `sudo ufw allow 8420/tcp` |
| Prints land off center | Settings, Shift labels or Shift tape |
| Prints too faint | Settings, How dark labels print |
| Port already used | `sudo bash install.sh --port 8500` |
| Anything else | `journalctl -u label-printer -n 50` |

## Room to grow

Any program on the network can print by sending a design to `/api/print`, the same way the page does. That's the way in for something like QR labels for a home inventory, with no change to this app. The request is JSON with the header `X-Label-Printer: 1`:

```
{"copies": 1, "design": {"media": {"id": "30334"}, "panels": [{"items": [
  {"type": "text", "text": "Cordless drill"},
  {"type": "code", "kind": "qr", "data": "ITEM-0042"}]}]}}
```

## Changes

- **1.0.1:** Small, Normal and Big only show when there are two or more texts to compare, because they did nothing for a single one.
- **1.0.0:** first version.
