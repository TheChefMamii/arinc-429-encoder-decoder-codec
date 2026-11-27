# arinc-429-encoder-decoder-codec
This is a system that displays standard values and errors within an ARINC 429 system, and decodes the data received from it. This is coded entirely for educational purposes; it may not fully reflect reality. It includes an explanation of the ARINC 429 system from a student's perspective. 

ARINC 429 is not a box or something, it's at E&E bay as a way for communication between computers like Autopilot Computer(FMC), GPS receiver, Cockpit screens. It's just wire harness on E&E bay but it's special for Airplane safety. It has twisted pair cable for protecting from electromagnetic interference and make flight safer.

**Let's learn about that mysterious cable which is very important.**

How could some wire be seriously important for flights what's their purpose?

They use twisted cable and voltage difference for keeping electromagnetic interference away from signals because they are carrying data. It's like plane's vein which is carrying blood to heart no blood, no life for planes.

**In what form does this 2-wire carry data?**

They carry it with 32 bits. like 32 package but only 19 package for message or data others helps it.


<img width="601" height="159" alt="vivaldi_EVSxCBNgb7" src="https://github.com/user-attachments/assets/0220d69a-f280-4cfc-b145-a1e039e9bc80" />

The image of that 32 bits.

As you see it has parts for different things. Do u imagine just 0 and 1 has toooo much value for computers and makes so many works for humanity?

**1-8 BITS Label bits:**
On computers or Phones, every time you see text files has their own extensions '.txt' or images have '.png'. It's like that labels for receiver computers. It says receiver to what decode it should use. My codec code makes that translate for you.

**9-10 BITS SDI(Source and destination identifier) bits:**
It's like selecting source for example Pilots have backup GPS systems that comes from same ARINC 429 cable, pilot could be change the source of the data comes from cable.
Looks like cargo firm that writes name of receiver or sender on cargo.
But when there is an extra data bit requirement, these 2 bits can be used as data bits.

**11-29 BITS Data bits:**
It's space for information in package. It's main part of Arinc 429 you could send information like altitude, speed, gps data or text. Normally it's only 19 bits about 2.4 bytes (0.0000024 MB) it can be look small but don't let its size fool you - at high speed(100 kbps), one full packet travels in just 0.32 milliseconds.

**30-31 BITS SSM bits:**
It's health test for the package. It shows, is that sensor gives wrong information or not? like border checkpoint for information.

<img width="320" height="113" alt="vivaldi_NjkrCX85X9" src="https://github.com/user-attachments/assets/3030fd16-afbf-423d-acde-121cdac36a21" />

The table shows the codes with their situation.


**32nd BIT Parity bit:**

The healthy package should always have an odd number of `1`s, so if there is an even number of `1`s, it adds another `1` to make it odd. But if the package arrives with an even number of `1`s, it knows the data is broken and doesn't accept it.
It's like putting a security signature on the data.

**About the Code:**
I designed the ARINC 429 logic myself like the 32-bit structure, label/SDI/SSM rules,
odd parity, and the differential voltage behavior but I'm not a programmer (i hope i will be), so I
described these rules to an AI and it helped me write the Python code.
I then tested the results against my own calculations.
This is an educational project and may not fully reflect real systems.



***How to Use:***
1. Install Python 3
2. Download the file and run python arinc429_tool.py
3. Pick a label, SDI and SSM, type a value, and click **Encode & Send**
4. The receiver section decodes it and checks parity.

On Linux you may need: `sudo apt install python3-tk`

<img width="902" height="822" alt="image" src="https://github.com/user-attachments/assets/915e2ab6-9b76-42bd-b923-5045e3c26511" />

