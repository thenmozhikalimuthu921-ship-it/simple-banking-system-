import mysql.connector
from decimal import Decimal, InvalidOperation
import getpass  # password input hidden

# Connect to MySQL

db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="thenmozhi"
)
cursor = db.cursor()


# Create Database & Tables

cursor.execute("CREATE DATABASE IF NOT EXISTS bankdb")
cursor.execute("USE bankdb")

#  accounts table - age & password columns 
cursor.execute("""
CREATE TABLE IF NOT EXISTS accounts (
    account_id INT PRIMARY KEY,
    name VARCHAR(50),
    age INT,
    password VARCHAR(100),
    balance DECIMAL(10,2) DEFAULT 0
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS transactions (
    txn_id INT AUTO_INCREMENT PRIMARY KEY,
    account_id INT,
    txn_type VARCHAR(20),
    amount DECIMAL(10,2),
    txn_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")
db.commit()  # save the sql code
print(" Database & Tables ready!")



# Banking Functions

#deposit
def deposit(account_id, amount):
    try:
        amount = Decimal(str(amount)) # use type casting
        if amount <= 0:
            print("❌ Invalid amount!")
            return
    except InvalidOperation:
        print("❌ Invalid amount format!")
        return

    cursor.execute("SELECT account_id FROM accounts WHERE account_id=%s", (account_id,))  #find the acc id
    if cursor.fetchone() is None:   # find the account id suppose nit found id print the not fount
        print("❌ Account not found!")
        return

    try:
        cursor.execute(
            "UPDATE accounts SET balance = balance + %s WHERE account_id = %s", #update the acc balance
            (amount, account_id)
        )
        cursor.execute(
            "INSERT INTO transactions (account_id, txn_type, amount) VALUES (%s, %s, %s)",  #insert the transctions table
            (account_id, "Deposit", amount)
        )
        db.commit()  # store permently
        print("✅ Deposit Successful!")
    except Exception as e:
        db.rollback()   # cancel the this process in show error
        print("❌ Deposit failed:", e)

#withdraw account
def withdraw(account_id, amount):
    try:
        amount = Decimal(str(amount))  # type cating used 
        if amount <= 0:
            print("❌ Invalid amount!")
            return
    except InvalidOperation:
        print("❌ Invalid amount format!")
        return

    try:
        db.start_transaction()  # this safe block  ('main content this code')
        cursor.execute("SELECT balance FROM accounts WHERE account_id=%s FOR UPDATE", (account_id,))
        result = cursor.fetchone()
        if not result:
            db.rollback()
            print("❌ Account not found!")
            return
        balance = Decimal(result[0])  #again use typecasting

        if balance >= amount:
            cursor.execute(
                "UPDATE accounts SET balance = balance - %s WHERE account_id = %s",  #using opeartion -
                (amount, account_id)
            )
            cursor.execute(
                "INSERT INTO transactions (account_id, txn_type, amount) VALUES (%s, %s, %s)",
                (account_id, "Withdraw", amount)
            )
            db.commit() #commit is store permently
            print("✅ Withdrawal Successful!")
        else:
            db.rollback()   #  suppose cancelled transaction 
            print("❌ Insufficient Balance!")
    except Exception as e:
        db.rollback()
        print("❌ Withdrawal failed:", e)

#chech balance
def check_balance(account_id):
    cursor.execute("SELECT balance FROM accounts WHERE account_id = %s", (account_id,))
    result = cursor.fetchone() # select one row in tuple format
    if result:
        bal = Decimal(result[0])   # usedd fetch after convert decimal stored arrays
        print(f"💰 Current Balance: ₹{bal:.2f}")  # last decimal allowd 2 currently formated
    else:
        print("❌ Account not found!")

#create account
def create_account():
    try:
        acc_id = int(input("Enter New Account ID: "))
    except ValueError:
        print("❌ Invalid Account ID!")
        return

    name = input("Enter Account Holder Name: ").strip()  # unwanted sapce and cahracters removed using method 
    if not name:
        print("❌ Name required!")
        return

    try:
        age = int(input("Enter Age: "))
        if age < 0:
            print("❌ Age cannot be negative!")
            return
    except ValueError:
        print("❌ Invalid Age!")
        return

    # 18 above  password  
    pwd = None
    if age >= 18:
        pwd = getpass.getpass("Set Password (Hidden): ").strip()
        if not pwd:
            print("❌ Password required for age 18 and above!")
            return

    try:
        balance = Decimal(input("Enter Opening Balance: ").strip())
        if balance < 0:
            print("❌ Opening balance can't be negative!")
            return
    except (InvalidOperation, ValueError):
        print("❌ Invalid balance amount!")
        return

    try:
        cursor.execute(
            "INSERT INTO accounts (account_id, name, age, password, balance) VALUES (%s, %s, %s, %s, %s)",
            (acc_id, name, age, pwd, balance)
        )
        db.commit()
        print("✅ Account Created Successfully!")
    except mysql.connector.Error as e:
        db.rollback()
        print("❌ Error:", e)

# tarnsfer bank account
def money_transfer(from_acc, to_acc, amount):
    try:
        amount = Decimal(str(amount))
        if amount <= 0:
            print("❌ Invalid transfer amount!")
            return
    except InvalidOperation:
        print("❌ Invalid amount format!")
        return

    try:
        db.start_transaction()

        cursor.execute("SELECT balance FROM accounts WHERE account_id=%s FOR UPDATE", (from_acc,))
        from_row = cursor.fetchone()
        if not from_row:
            db.rollback()
            print("❌ From Account not found!")
            return
        from_balance = Decimal(from_row[0])

        cursor.execute("SELECT account_id FROM accounts WHERE account_id=%s FOR UPDATE", (to_acc,))
        if cursor.fetchone() is None:
            db.rollback()
            print("❌ To Account not found!")
            return

        if from_balance < amount:
            db.rollback()
            print("❌ Insufficient Balance!")
            return

        cursor.execute("UPDATE accounts SET balance = balance - %s WHERE account_id = %s", (amount, from_acc))
        cursor.execute("INSERT INTO transactions (account_id, txn_type, amount) VALUES (%s,%s,%s)",
                       (from_acc, "Transfer Out", amount))

        cursor.execute("UPDATE accounts SET balance = balance + %s WHERE account_id = %s", (amount, to_acc))
        cursor.execute("INSERT INTO transactions (account_id, txn_type, amount) VALUES (%s,%s,%s)",
                       (to_acc, "Transfer In", amount))

        db.commit()
        print(f"✅ Successfully Transferred ₹{amount:.2f} from A/C {from_acc} to A/C {to_acc}")
    except Exception as e:
        db.rollback()
        print("❌ Transfer Failed:", e)

 #last one exit no
def exit_app():
    try:
        db.close()
    except:
        pass
    print("👋 Exiting... Thank you for banking with us!")


# Main Menu

while True:
    print("\n********* Banking System *********")
    print("1. Create Account")
    print("2. Deposit")
    print("3. Withdraw")
    print("4. Check Balance")
    print("5. Exit")
    print("6. Transfer")

    choice = input("Enter choice: ").strip()

    if choice == "1":
        create_account()
    elif choice == "2":
        acc = int(input("Enter Account ID: "))
        amt = input("Enter Amount: ")
        deposit(acc, amt)
    elif choice == "3":
        acc = int(input("Enter Account ID: "))
        amt = input("Enter Amount: ")
        withdraw(acc, amt)
    elif choice == "4":
        acc = int(input("Enter Account ID: "))
        check_balance(acc)
    elif choice == "5":
        exit_app()
        break
    elif choice == "6":
        from_acc = int(input("From Account ID: "))
        to_acc   = int(input("To Account ID: "))
        amt = input("Enter Amount to Transfer: ")
        money_transfer(from_acc, to_acc, amt)
    else:
        print("❌ Invalid Choice! Try again.")
