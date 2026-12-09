import streamlit as st
import pandas as pd

st.set_page_config(
	page_title="Harvesta - Fresh From Farm",
	page_icon="🌱",
	layout="wide"
)

st.title("🌱 Harvesta - Fresh From Farm")

st.write("Welcome to Harvesta!")

st.write("Connecting farmers directly with customers.")

menu = st.sidebar.selectbox(
	"Navigation",
	["Home", "Products", "Farmers", "Cart", "About"]
)

if menu == "Home":
	st.header("Welcome to Harvesta")
	st.success("Fresh products directly from farmers!")

elif menu == "Products":
	st.header("Our Products")

	products = pd.DataFrame({
		"Product": ["Tomato", "Potato", "Carrot", "Onion"],
		"Price (₹/kg)": [40, 30, 50, 35]
	})

	st.dataframe(products)

elif menu == "Farmers":
	st.header("Our Farmers")
	st.write("Connect with local farmers.")

elif menu == "Cart":
	st.header("Shopping Cart")
	st.write("Your cart is empty.")

elif menu == "About":
	st.header("About Harvesta")
	st.write("Fresh From Farm is a farm-to-customer platform.")
