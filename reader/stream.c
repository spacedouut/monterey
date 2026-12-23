// SPDX-License-Identifier: Unlicense
/* A Mac USB serial port can drop bytes if the producer outruns its tty queue.
 * Keep just one block in flight. The host can request the same block again.
 */
#include <nolibc.h>

int main(void)
{
	static char block[16384];
	struct pollfd input = { .fd = 0, .events = POLLIN };
	ssize_t count, sent;
	char ack;

	for (;;) {
		size_t used = 0;

		while (used < sizeof(block)) {
			count = read(3, block + used, sizeof(block) - used);
			if (count < 0)
				return 1;
			if (!count)
				break;
			used += count;
		}
		if (!used)
			return 0;
		do {
			for (size_t pos = 0; pos < used; pos += sent) {
				sent = write(1, block + pos, used - pos);
				if (sent <= 0)
					return 1;
			}
			if (poll(&input, 1, 30000) != 1 || read(0, &ack, 1) != 1)
				return 1;
		} while (ack == '-');
		if (ack != '+')
			return 1;
	}
}
