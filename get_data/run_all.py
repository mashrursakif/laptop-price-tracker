import startech
import techland
import skyland

from datetime import datetime
from zoneinfo import ZoneInfo

for retailer in [startech, techland, skyland]:
    print(f"Gathering data. Started at {datetime.now(ZoneInfo("Asia/Dhaka"))}")

    retailer.main()

    print(f"Gathering data. Finished at {datetime.now(ZoneInfo("Asia/Dhaka"))}")
